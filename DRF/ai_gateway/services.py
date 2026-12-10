import requests
from django.conf import settings
from PIL import Image

# AI 서버 실패 이유 (검사 기록 error_message 에 그대로 저장 · 04 · 2_업무API 6-3)
CONNECTION_ERROR_MESSAGE = "AI 서버에 연결할 수 없습니다."
TIMEOUT_MESSAGE = "AI 서버 응답 시간이 초과되었습니다."
BAD_STATUS_MESSAGE = "AI 서버가 오류를 응답했습니다. (코드 {code})"
BAD_RESPONSE_MESSAGE = "AI 서버 응답 형식이 올바르지 않습니다."

# 클래스 이름 최대 길이 = insp_detection_box.label (max_length=50) · PostgreSQL 은 넘으면 저장 오류 (RF67)
LABEL_MAX_LENGTH = 50


class AigServerError(Exception):
    """
    AI 서버(FastAPI) 호출 실패 — 연결 실패 · 시간 초과 · 오류 응답 · 잘못된 응답
    - str(error) 가 위의 실패 이유 문장 (검사 기록에 저장)
    """


def aig_load_image(image_file):
    """
    [이미지 읽기]
    업로드된 파일 → Pillow 이미지 (가로 · 세로 크기용)

    - serializer 검사 과정에서 파일을 한 번 읽었기 때문에
      seek(0) 으로 처음 위치로 되돌린 뒤 다시 읽습니다.
    - 크기만 쓰므로 머리 부분만 읽고 픽셀 전체는 풀지 않음 (RF50)
    """
    image_file.seek(0)
    return Image.open(image_file)


def aig_analyze_image(image_file):
    """
    [AI 분석] FastAPI 서버(ai-server/)에 이미지를 보내고 검출 결과를 받음 (04 · 2_업무API 6-2)

    입력 : 업로드된 이미지 파일 (원본 그대로 보냄 · 다시 압축하지 않음 → FastAPI 단독 결과와 같음)
    출력 :
    {
        "detections": [{"class_id": int, "label": str, "confidence": float, "bbox": [x1, y1, x2, y2]}],
        "model_name": str,
        "inference_ms": float,
    }
    - OK / NG 판정은 하지 않음 → inspections.services._insp_judge_inference() 가 함
    - 실패하면 AigServerError (실패 이유 4가지를 나눠서)
    - 라이브 이벤트(이미지 들어오면 → 저장 → 분석)에서도 이 함수를 그대로 호출합니다.
    """

    # 1️⃣ 원본 파일을 처음 위치로 (aig_load_image 가 한 번 읽었기 때문)
    image_file.seek(0)
    content_type = getattr(image_file, "content_type", None) or "application/octet-stream"

    # 2️⃣ FastAPI 서버로 전송 (시간 제한 settings.AI_SERVER_TIMEOUT)
    try:
        response = requests.post(
            f"{settings.AI_SERVER_URL}/predict",
            files={"image": (image_file.name, image_file, content_type)},
            timeout=settings.AI_SERVER_TIMEOUT,
        )
    except requests.Timeout as error:
        raise AigServerError(TIMEOUT_MESSAGE) from error
    except requests.RequestException as error:
        raise AigServerError(CONNECTION_ERROR_MESSAGE) from error

    if response.status_code != 200:
        raise AigServerError(BAD_STATUS_MESSAGE.format(code=response.status_code))

    # 3️⃣ 응답 모양 검사 → 필요한 값만 꺼내서 반환 (파일 이름 · 크기는 DRF 가 원본 기준으로 채움)
    try:
        data = response.json()
        detections = []
        for d in data["detections"]:
            bbox = [float(v) for v in d["bbox"]]
            if len(bbox) != 4:
                raise ValueError("bbox 는 4개 값")
            label = str(d["label"])
            if len(label) > LABEL_MAX_LENGTH:   # DB 칸보다 긴 이름 → 잘못된 응답 (RF67)
                raise ValueError("label 은 50자 이하")
            confidence = float(d["confidence"])
            if not 0 <= confidence <= 1:   # 0 ~ 1 밖 · NaN → 잘못된 응답 (DB CHECK 에서 500 이 나지 않게 · RF48)
                raise ValueError("confidence 는 0 ~ 1")
            detections.append({
                "class_id": int(d["class_id"]),
                "label": label,
                "confidence": confidence,
                "bbox": bbox,
            })
        return {
            "detections": detections,
            "model_name": str(data["model_name"]),
            "inference_ms": float(data["inference_ms"]),
        }
    except (ValueError, KeyError, TypeError) as error:
        raise AigServerError(BAD_RESPONSE_MESSAGE) from error