# 04-2. 업무 API 상세 명세

| 항목 | 내용 |
| --- | --- |
| 문서 | 04 API명세서 — [API 목록](README.md) |
| 버전 | v1.10 |
| 작성일 | 2026-12-10 |
| 관련 문서 | [01 기능정의서](../01_기능정의서.md)(F-ID) · [06 · 2-2_데이터파이프라인](../06_실행검증및연결도/2-2_데이터파이프라인.md)(P 단계) · [03 · 1_데이터기준](../03_테이블명세서/1_데이터기준.md) · [06 · 1-1_실행검증](../06_실행검증및연결도/1-1_실행검증.md) |

상태 표시: ✅ 구현됨 · **API ID**(API-3-1 ~ API-6-2)는 v1.6 부터 쓰던 번호에 `API-` 를 붙인 것입니다. (v1.9) ([README 1장](README.md))

---

## 4. 검사 (`inspections`)

### API-4-1. AI 추론 `POST /insp/api/inference/` ✅

`multipart/form-data` · `Authorization: Bearer` 필요 · 처리 순서와 저장은 [06 · 2-2_데이터파이프라인 4 · 5장](../06_실행검증및연결도/2-2_데이터파이프라인.md)

| 요청 필드 | 형식 | 필수 | 규칙 |
| --- | --- | --- | --- |
| image | 파일 | O | **jpg · jpeg · png** 만 (확장자와 실제 내용을 둘 다 봄, v1.10) · Pillow 로 열리는지 검사 · 10MB 이하. 파일 이름 길이는 제한 없음 (원본 파일은 저장용 이름만 자름, v1.10) |
| device_code | 문자열 | X | 등록된 장치 코드 (대 · 소문자 구분). 없거나 빈 값이면 `web-upload`, 앞뒤 공백은 무시 (v1.10) |

200 (성공)

```json
{
  "attempt_id": 1,
  "file_name": "kimchi.jpg",
  "width": 1920,
  "height": 1080,
  "device_code": "web-upload",
  "is_device_on": true,
  "is_defect": true,
  "detections": [
    {"class_id": 1, "label": "plastic_stone_metal", "confidence": 0.91, "bbox": [120.0, 80.0, 180.0, 140.0]},
    {"class_id": 1, "label": "plastic_stone_metal", "confidence": 0.77, "bbox": [400.0, 300.0, 450.0, 360.0]},
    {"class_id": 3, "label": "insect", "confidence": 0.64, "bbox": [900.0, 500.0, 930.0, 520.0]}
  ],
  "confidence": 0.91,
  "model_name": "kimchi-yolo11-exp001",
  "inference_ms": 85.3
}
```

| 응답 필드 | 뜻 | 저장 위치 |
| --- | --- | --- |
| attempt_id | 추론 번호. 상세 조회 API-5-2 에 씀 | insp_inference_attempt.id |
| file_name · width · height | 업로드 파일명 · 원본 이미지 크기 (px) | file_name 만 저장 (크기는 원본에서 다시 알 수 있음) |
| device_code · is_device_on | 검사한 장치 · 그 순간 상태 | insp_inference_attempt.device_id · is_device_on |
| is_defect | 불량 여부 → `true` = NG. **DRF 가 판정** ([01 기능정의서 4-1](../01_기능정의서.md), v1.8) | insp_inference_result.decision |
| detections[] | 검출 박스 (class_id, label, confidence, bbox = [x1, y1, x2, y2] 원본 픽셀). FastAPI API-6-2 결과 그대로 (`class_id` 는 v1.8 추가) | insp_detection_box 1개당 1줄 (`class_id` 는 저장 안 함) |
| confidence | 불량 클래스 박스 중 최고 확신도, DRF 가 계산 (없으면 0.0) | insp_inference_result.confidence (불량 박스 0개면 NULL · RF19) |
| model_name · inference_ms | 사용한 모델 · 모델 추론 시간 (ms) | insp_inference_attempt.ai_model_id · insp_inference_result.inference_ms |

오류 (실제 응답)

| 코드 | 경우 | 응답 | 저장 |
| --- | --- | --- | --- |
| 400 | 파일 없음 | `{"image": ["파일이 제출되지 않았습니다."]}` | 안 함 |
| 400 | 이미지 아님 · 깨진 파일 | `{"image": ["유효한 이미지 파일을 업로드하세요. 업로드하신 파일은 이미지 파일이 아니거나 손상된 이미지 파일입니다."]}` | 안 함 |
| 400 | 10MB 초과 | `{"image": ["이미지는 10MB 이하만 올릴 수 있습니다."]}` | 안 함 |
| 400 | jpg · jpeg · png 가 아님 (확장자만 바꾼 GIF 등 포함, v1.10) | `{"image": ["jpg · jpeg · png 파일만 올릴 수 있습니다."]}` | 안 함 |
| 400 | 없는 장치 | `{"device_code": ["등록되지 않은 장치입니다."]}` | 안 함 |
| 401 | 토큰 없음 (만료 · 잘못된 토큰은 API-3-4 의 `token_not_valid` 응답) | `{"detail": "자격 인증 데이터가 제공되지 않았습니다."}` | 안 함 |
| 409 | 장치 꺼짐 | `{"detail": "컨베이어 카메라 1 장치가 꺼져 있습니다. 장치를 켠 뒤 다시 시도해주세요.", "attempt_id": 3, "device_code": "camera-01", "is_device_on": false}` | FAILED (`is_device_on = False`) |
| 503 | AI 서버 장애 (연결 실패 · 시간 초과 · 오류 응답 · 잘못된 응답, 6-3) | `{"detail": "AI 서버에 연결할 수 없습니다. 잠시 후 다시 시도해주세요.", "attempt_id": 4}` (`detail` 앞부분은 경우마다 6-3 의 문장) | FAILED (`is_device_on = True`) |

- 409 · 503 도 실패한 검사가 저장되므로 `attempt_id` 가 옵니다. 상세 조회(API-5-2)로 실패 이유와 원본 이미지를 다시 볼 수 있습니다.
- 저장되는 실패 이유는 응답 문장의 앞부분입니다: `"<장치 이름> 장치가 꺼져 있습니다."` 와 6-3 표의 AI 서버 실패 문장 4가지 ([03 · 2_데이터정의](../03_테이블명세서/2_데이터정의.md))

### API-4-2. 장치 목록 `GET /insp/api/devices/` ✅

장치 번호순. 화면 ⑥ 드롭다운과 체크박스가 씁니다.

```json
// 200
[
  {"code": "web-upload", "name": "웹 업로드", "type": "upload", "is_device_on": true, "can_turn_off": false},
  {"code": "camera-01", "name": "컨베이어 카메라 1", "type": "camera", "is_device_on": true, "can_turn_off": true}
]
```

| 응답 필드 | 뜻 |
| --- | --- |
| type | `upload` / `camera` |
| is_device_on | 지금 켜져 있는지 |
| can_turn_off | 끌 수 있는 장치인지 (카메라만 `true`). 화면은 `false` 면 체크박스를 회색으로 |

| 코드 | 경우 | 응답 |
| --- | --- | --- |
| 401 | 토큰 없음 (만료 · 잘못된 토큰은 API-3-4 의 `token_not_valid` 응답) | `{"detail": "자격 인증 데이터가 제공되지 않았습니다."}` |

### API-4-3. 장치 켜기 / 끄기 `PATCH /insp/api/devices/<code>/` ✅

JSON 만 · `Authorization: Bearer` 필요

```json
// 요청
{"is_device_on": false}

// 200 (바뀐 장치)
{"code": "camera-01", "name": "컨베이어 카메라 1", "type": "camera", "is_device_on": false, "can_turn_off": true}
```

| 코드 | 경우 | 응답 |
| --- | --- | --- |
| 400 | 웹 업로드를 끄려고 함 | `{"is_device_on": ["웹 업로드는 끌 수 없습니다. 카메라만 켜고 끌 수 있습니다."]}` |
| 400 | true/false 로 읽을 수 없는 값 · `null` | `{"is_device_on": ["유효한 불리언이어야 합니다."]}` · `null` 은 `["이 필드는 null일 수 없습니다."]` |
| 401 | 토큰 없음 (만료 · 잘못된 토큰은 API-3-4 의 `token_not_valid` 응답) | `{"detail": "자격 인증 데이터가 제공되지 않았습니다."}` |
| 403 | 일반 사용자 | `{"detail": "이 작업을 수행할 권한이 없습니다."}` |
| 404 | 없는 장치 코드 | `{"detail": "No InspDevice matches the given query."}` |
| 415 | JSON 이 아닌 본문 | `{"detail": "요청된 \"application/x-www-form-urlencoded\"가 지원되지 않는 미디어 형태입니다."}` |

- `code` · `name` · `type` 은 보내도 바뀌지 않습니다. (읽기 전용)
- `is_device_on` 은 `true` / `false` 말고도 DRF 가 읽는 글자(`"true"` · `"false"` · `"on"` · `"off"` · `"yes"` · `"no"` · `"1"` · `"0"` 등)를 받습니다. `{}` 를 보내면 바뀌는 것 없이 200 입니다. (실행 확인, v1.10)

---

## 6. AI 서버 (FastAPI, 내부)

| 항목 | 내용 |
| --- | --- |
| 호출하는 곳 | DRF `ai_gateway/services.py` 만. 브라우저는 부르지 않음 |
| 주소 | `http://127.0.0.1:8001` (127.0.0.1 에만 열림 · 외부 공개 안 함) |
| 인증 | 없음 — 같은 PC 안의 내부 호출로만 제한 |
| 역할 | 이미지 검증 · 모델 추론 · 검출 결과 반환. **OK / NG 판정 · DB 저장 · 회원 인증은 하지 않음** ([01 기능정의서 4-1](../01_기능정의서.md)) |
| 모델 | `final_best.pt` (exp001) · imgsz 1280 · conf 0.25 · iou 0.7 (Ultralytics 기본값) — 학습 평가 때와 같은 값 |
| 클래스 | ID 0 ~ 6, 이름은 학습 기준 `AI/detection-model/configs/dataset.yaml` 그대로 |
| 모델 로딩 | 서버 시작 때 1번 읽고 요청마다 다시 씀 |

### API-6-1. 상태 확인 `GET /health`

| 코드 | 경우 | 응답 |
| --- | --- | --- |
| 200 | 서버 켜짐 · 모델 준비됨 | `{"status": "ok", "model_loaded": true, "model_name": "kimchi-yolo11-exp001", "model_file": "final_best.pt"}` |
| 503 | 서버는 켜졌지만 모델을 읽지 못함 (파일 없음 등) | `{"status": "error", "model_loaded": false, "model_name": "kimchi-yolo11-exp001", "model_file": "final_best.pt"}` |

- 서버 실행 · 모델 로딩 · 실제 추론 성공은 서로 다른 검증입니다. `/health` 200 은 앞의 둘까지만 뜻합니다.

### API-6-2. 이물 검출 `POST /predict`

`multipart/form-data` · 필드 `image` (검사 이미지 1장)

200 (성공)

```json
{
  "detections": [
    {"class_id": 1, "label": "plastic_stone_metal", "confidence": 0.9132, "bbox": [120.0, 80.0, 180.0, 140.0]},
    {"class_id": 3, "label": "insect", "confidence": 0.6407, "bbox": [900.0, 500.0, 930.0, 520.0]}
  ],
  "model_name": "kimchi-yolo11-exp001",
  "inference_ms": 85.3
}
```

| 응답 필드 | 뜻 | 만드는 방법 | DRF 저장 위치 |
| --- | --- | --- | --- |
| detections[].class_id | 클래스 번호 0 ~ 6 | YOLO `boxes.cls` | 저장 안 함 (`label` 로 저장) |
| detections[].label | 클래스 이름 | 모델 `names[class_id]` | insp_detection_box.label |
| detections[].confidence | 확신도 0 ~ 1 (소수 넷째 자리) | YOLO `boxes.conf` | insp_detection_box.confidence |
| detections[].bbox | `[x1, y1, x2, y2]` 원본 이미지 픽셀 (소수 첫째 자리) | YOLO `boxes.xyxy` | insp_detection_box.x1 · y1 · x2 · y2 |
| model_name | 모델 키 | FastAPI 설정 | insp_inference_attempt.ai_model (`insp_ai_model.model_key` 와 같아야 함) |
| inference_ms | 모델 추론 시간 (ms) | 추론 앞뒤 시간 차이 | insp_inference_result.inference_ms |

- **검출 없음은 오류가 아닙니다.** 200 + `"detections": []` 로 응답하고, DRF 는 `OK` 로 저장합니다. (확신도 NULL)
- 확신도 0.25 미만 박스는 응답에 넣지 않습니다. 판정용 값(`is_defect` · 최고 확신도)은 돌려주지 않습니다. (v1.8, 판정은 DRF)
- 받은 파일은 메모리에서만 열고 저장하지 않습니다. 요청 값을 서버 파일 경로로 쓰지 않습니다.
- 이미지 형식(jpg · jpeg · png 만)은 DRF 가 먼저 검사합니다 (API-4-1 · RF32). FastAPI 는 Pillow 가 여는 형식이면 모두 받지만(GIF · BMP 등), 내부 호출이라 DRF 를 거친 이미지만 들어옵니다. (RF56)

오류

| 코드 | 경우 | 응답 |
| --- | --- | --- |
| 400 | 이미지가 아님 · 깨진 파일 | `{"detail": "이미지 파일이 아닙니다."}` |
| 413 | 10MB 초과 | `{"detail": "이미지는 10MB 이하만 올릴 수 있습니다."}` |
| 422 | `image` 필드 없음 | FastAPI 기본 입력 오류 형식 |
| 500 | 추론 중 오류 | `{"detail": "추론 중 오류가 발생했습니다."}` |
| 503 | 모델이 준비되지 않음 | `{"detail": "모델이 준비되지 않았습니다."}` |

### 6-3. DRF 가 AI 서버 응답을 처리하는 방법

| 경우 | 저장 (`insp_inference_attempt`) | 저장되는 실패 이유 (`error_message`) | 브라우저 응답 (API-4-1) |
| --- | --- | --- | --- |
| 200 + 형식이 맞음 | SUCCESS + 결과 · 박스 (DRF 가 OK / NG 판정) | - | 200 |
| 연결 실패 (서버 꺼짐) | FAILED | `AI 서버에 연결할 수 없습니다.` | 503 |
| 시간 초과 (8초) | FAILED | `AI 서버 응답 시간이 초과되었습니다.` | 503 |
| 오류 응답 (200 이 아님) | FAILED | `AI 서버가 오류를 응답했습니다. (코드 500)` | 503 |
| 잘못된 응답 (JSON 아님 · 필드 빠짐 · 모르는 모델 이름 · 확신도가 0 ~ 1 밖이거나 NaN · 클래스 이름이 50자 초과) | FAILED | `AI 서버 응답 형식이 올바르지 않습니다.` | 503 |

- 어떤 실패도 OK / NG 로 저장하지 않고, 가짜 결과로 대신하지 않습니다.
- 시간 초과 8초는 브라우저 요청 제한(10초, `static/js/api.js`)보다 짧게 둡니다. 그래야 화면이 실패를 보여 줄 때 서버에도 실패로 저장됩니다.
- DRF 는 업로드된 원본 파일을 **다시 압축하지 않고 그대로** 보냅니다. 다시 압축하면 픽셀이 바뀌어 확신도가 FastAPI 단독 결과와 달라집니다. ([06 · 1-2_인증화면AI검증 17장](../06_실행검증및연결도/1-2_인증화면AI검증.md) AI4)
- 판정은 `inspections/services.py` 의 `_insp_judge_inference()` 가 합니다. 불량 클래스(`settings.NOT_DEFECT_CLASSES` 에 없는 클래스) 박스가 1개 이상이면 `is_defect = true`, `confidence` = 불량 박스 중 최고 확신도입니다.
- DRF 가 이미지 · 10MB 검사(API-4-1 의 400)를 먼저 하므로 FastAPI 의 400 · 413 · 422 는 보통 나오지 않습니다. 나오면 "오류 응답" 으로 처리합니다.

---

## 검증

| API | 검증 ([06 · 1-1_실행검증](../06_실행검증및연결도/1-1_실행검증.md)) |
| --- | --- |
| API-4-1 추론 | A1 (409) · A2 (기본 장치) · A3 (없는 장치 400), 9장 P1 ~ P7 (저장), [1-2_인증화면AI검증 17장](../06_실행검증및연결도/1-2_인증화면AI검증.md) AI3 ~ AI6 (실제 AI 서버) |
| API-4-2 장치 목록 | A6 (로그인 없이 401, v1.4 까지 403) · A8 (`can_turn_off`) |
| API-4-3 켜기 / 끄기 | A4 (일반 사용자 403) · A5 (관리자 200) · A7 (웹 업로드 400) |
