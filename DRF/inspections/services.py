from django.conf import settings
from django.db import transaction

from ai_gateway.services import AIServerError, analyze_image, load_image   # AI 서버 호출은 통로(ai_gateway)에 맡김
from dashboard.services import build_class_mart, build_mart, save_raw

from .models import AIModel, DetectionBox, InferenceAttempt, InferenceResult

# 실패 이유 (DB 에 저장되는 문장, 화면 안내는 view 가 뒤에 덧붙임)
DEVICE_OFF_MESSAGE = "{name} 장치가 꺼져 있습니다."
AI_SERVER_ERROR_MESSAGE = "AI 서버에 연결할 수 없습니다."


def run_inspection(*, user, device, image_file, requested_at):
    """
    [검사 1회 실행] 장치 확인 → AI 추론 → 기록 저장
    (HTTP 를 모르는 검사 흐름 · 나중에 컨베이어 카메라도 이 함수를 그대로 사용)

    반환 : (attempt, ai_result, image_size)
    - 장치 꺼짐   : (FAILED 시도, None, None)          → view 가 409
    - AI 서버 장애 : (FAILED 시도, None, None)          → view 가 503
    - 성공        : (SUCCESS 시도, AI 결과, (가로, 세로)) → view 가 200
    """

    # 1️⃣ 장치가 꺼져 있으면 AI 를 부르지 않고 실패로 기록
    if not device.is_device_on:
        attempt = save_inspection(
            user=user, device=device, image_file=image_file, requested_at=requested_at,
            error_message=DEVICE_OFF_MESSAGE.format(name=device.name),
        )
        return attempt, None, None

    # 2️⃣ 이미지 읽기 → AI 분석 (ai_gateway → FastAPI)
    image = load_image(image_file)
    try:
        ai_result = analyze_image(image)
    except AIServerError:
        attempt = save_inspection(
            user=user, device=device, image_file=image_file, requested_at=requested_at,
            error_message=AI_SERVER_ERROR_MESSAGE,
        )
        return attempt, None, None

    # 3️⃣ 성공 → 결과까지 저장
    attempt = save_inspection(
        user=user, device=device, image_file=image_file, requested_at=requested_at,
        ai_result=ai_result,
    )
    return attempt, ai_result, (image.width, image.height)


@transaction.atomic
def save_inspection(*, user, device, image_file, requested_at, ai_result=None, error_message=None) -> InferenceAttempt:
    """
    [검사 기록 저장] 검사 요청 1회 → 추론 시도 · 원본 · 결과 · 박스 · 검사 마트 · 클래스별 마트

    - 한 트랜잭션: 중간에 하나라도 실패하면 DB 저장은 전부 없던 일로 되돌림
    - 성공 : ai_result = FastAPI 응답 (analyze_image 결과)
    - 실패 : ai_result 없이 error_message 만 (장치 꺼짐 · AI 서버 장애)
      → 추론 시도 · 원본 · 검사 마트만 생기고, 결과 · 박스 · 클래스별 마트는 없음
    """

    # 실제로 추론한 모델 (실패해서 응답이 없으면 설정의 기본 모델)
    model_key = ai_result["model_name"] if ai_result else settings.AI_MODEL_KEY
    ai_model = AIModel.objects.get(model_key=model_key)

    # 1️⃣ 추론 시도 (장치 상태는 지금 값을 복사 → 검사 당시 값으로 남음)
    attempt = InferenceAttempt.objects.create(
        user=user,
        device=device,
        ai_model=ai_model,
        is_device_on=device.is_device_on,
        file_name=image_file.name,
        status=InferenceAttempt.Status.SUCCESS if ai_result else InferenceAttempt.Status.FAILED,
        error_message=error_message,
        requested_at=requested_at,
    )

    # 2️⃣ 원본 (실패해도 저장)
    save_raw(attempt, image_file)

    # 3️⃣ 결과 · 박스 (성공했을 때만)
    if ai_result:
        detections = ai_result["detections"]
        result = InferenceResult.objects.create(
            attempt=attempt,
            decision="NG" if ai_result["is_defect"] else "OK",
            confidence=ai_result["confidence"] if detections else None,   # 0개면 0.0 → NULL
            box_count=len(detections),
            inference_ms=ai_result["inference_ms"],
        )
        DetectionBox.objects.bulk_create([
            DetectionBox(
                result=result, label=d["label"], confidence=d["confidence"],
                x1=d["bbox"][0], y1=d["bbox"][1], x2=d["bbox"][2], y2=d["bbox"][3],
            )
            for d in detections
        ])

    # 4️⃣ 마트 2개
    build_mart(attempt)
    build_class_mart(attempt)

    return attempt