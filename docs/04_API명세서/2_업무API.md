# 04-2. 업무 API 상세 명세

| 항목 | 내용 |
| --- | --- |
| 문서 | 04 API명세서 — [API 목록](README.md) |
| 버전 | v1.7 (옛 `13_API명세서.md` 4장 · 6장 · 7장 일부를 옮김 · 내용은 v1.6.2 그대로) |
| 작성일 | 2026-12-07 |
| 관련 문서 | [01 기능정의서](../01_기능정의서.md)(F-ID) · [06 · 2_기능구현파이프라인](../06_실행검증및연결도/2_기능구현파이프라인.md)(P 단계) · [03 · 1_데이터기준](../03_테이블명세서/1_데이터기준.md) · [06 · 1_실행검증](../06_실행검증및연결도/1_실행검증.md) |

상태 표시: ✅ 구현됨 · **API 번호**(3-1 ~ 6-2)는 v1.6 부터 쓰던 번호 그대로입니다. ([README 1장](README.md))

---

## 4. 검사 (`inspections`)

### 4-1. AI 추론 `POST /inspections/api/inference/` ✅

`multipart/form-data` · `Authorization: Bearer` 필요 · 처리 순서와 저장은 [06 · 2_기능구현파이프라인 4 · 5장](../06_실행검증및연결도/2_기능구현파이프라인.md)

| 요청 필드 | 형식 | 필수 | 규칙 |
| --- | --- | --- | --- |
| image | 파일 | O | 이미지 파일 (Pillow 로 열리는지 검사), 10MB 이하 |
| device_code | 문자열 | X | 등록된 장치 코드. 없으면 `web-upload` |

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
    {"label": "plastic_stone_metal", "confidence": 0.91, "bbox": [120, 80, 180, 140]},
    {"label": "plastic_stone_metal", "confidence": 0.77, "bbox": [400, 300, 450, 360]},
    {"label": "insect", "confidence": 0.64, "bbox": [900, 500, 930, 520]}
  ],
  "confidence": 0.91,
  "model_name": "kimchi-yolo11-exp001",
  "inference_ms": 85.3
}
```

| 응답 필드 | 뜻 | 저장 위치 |
| --- | --- | --- |
| attempt_id | 추론 번호. 상세 조회 5-2 에 씀 | inferenceattempt.id |
| file_name · width · height | 업로드 파일명 · 원본 이미지 크기 (px) | file_name 만 저장 (크기는 원본에서 다시 알 수 있음) |
| device_code · is_device_on | 검사한 장치 · 그 순간 상태 | inferenceattempt.device_id · is_device_on |
| is_defect | 불량 여부 → `true` = NG | inferenceresult.decision |
| detections[] | 검출 박스 (label, confidence, bbox = [x1, y1, x2, y2] 원본 픽셀) | detectionbox 1개당 1줄 |
| confidence | 불량 클래스 박스 중 최고 확신도 (없으면 0.0) | inferenceresult.confidence (박스 0개면 NULL) |
| model_name · inference_ms | 사용한 모델 · 모델 추론 시간 (ms) | inferenceattempt.ai_model_id · inferenceresult.inference_ms |

오류 (실제 응답)

| 코드 | 경우 | 응답 | 저장 |
| --- | --- | --- | --- |
| 400 | 파일 없음 | `{"image": ["파일이 제출되지 않았습니다."]}` | 안 함 |
| 400 | 이미지 아님 · 깨진 파일 | `{"image": ["유효한 이미지 파일을 업로드하세요. 업로드하신 파일은 이미지 파일이 아니거나 손상된 이미지 파일입니다."]}` | 안 함 |
| 400 | 10MB 초과 | `{"image": ["이미지는 10MB 이하만 올릴 수 있습니다."]}` | 안 함 |
| 400 | 없는 장치 | `{"device_code": ["등록되지 않은 장치입니다."]}` | 안 함 |
| 401 | 토큰 없음 (만료 · 잘못된 토큰은 3-4 의 `token_not_valid` 응답) | `{"detail": "자격 인증 데이터가 제공되지 않았습니다."}` | 안 함 |
| 409 | 장치 꺼짐 | `{"detail": "컨베이어 카메라 1 장치가 꺼져 있습니다. 장치를 켠 뒤 다시 시도해주세요.", "attempt_id": 3, "device_code": "camera-01", "is_device_on": false}` | FAILED (`is_device_on = False`) |
| 503 | AI 서버 장애 | `{"detail": "AI 서버에 연결할 수 없습니다. 잠시 후 다시 시도해주세요.", "attempt_id": 4}` | FAILED (`is_device_on = True`) |

- 409 · 503 도 실패한 검사가 저장되므로 `attempt_id` 가 옵니다. 상세 조회(5-2)로 실패 이유와 원본 이미지를 다시 볼 수 있습니다.
- 저장되는 실패 이유는 응답 문장의 앞부분입니다: `"<장치 이름> 장치가 꺼져 있습니다."` · `"AI 서버에 연결할 수 없습니다."` ([03 · 2_데이터정의](../03_테이블명세서/2_데이터정의.md))

### 4-2. 장치 목록 `GET /inspections/api/devices/` ✅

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
| 401 | 토큰 없음 (만료 · 잘못된 토큰은 3-4 의 `token_not_valid` 응답) | `{"detail": "자격 인증 데이터가 제공되지 않았습니다."}` |

### 4-3. 장치 켜기 / 끄기 `PATCH /inspections/api/devices/<code>/` ✅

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
| 400 | true/false 가 아님 | `{"is_device_on": ["유효한 불리언이어야 합니다."]}` |
| 401 | 토큰 없음 (만료 · 잘못된 토큰은 3-4 의 `token_not_valid` 응답) | `{"detail": "자격 인증 데이터가 제공되지 않았습니다."}` |
| 403 | 일반 사용자 | `{"detail": "이 작업을 수행할 권한이 없습니다."}` |
| 404 | 없는 장치 코드 | `{"detail": "No Device matches the given query."}` |
| 415 | JSON 이 아닌 본문 | `{"detail": "요청된 \"application/x-www-form-urlencoded\"가 지원되지 않는 미디어 형태입니다."}` |

- `code` · `name` · `type` 은 보내도 바뀌지 않습니다. (읽기 전용)

---

## 6. AI 서버 (FastAPI, 내부)

브라우저는 부르지 않습니다. DRF 의 `ai_gateway/services.py` 만 호출합니다. (127.0.0.1 에만 열림)

### 6-1. 상태 확인 `GET /health` ✅

```json
// 200
{"status": "ok", "model_name": "kimchi-yolo11-exp001", "model_file": "final_best.pt"}
```

### 6-2. 이물 검출 `POST /predict` ✅

`multipart/form-data` · 필드 `image` (파일). 모델: imgsz 1280, conf 0.25

```json
// 200
{
  "file_name": "image.jpg",
  "width": 1920,
  "height": 1080,
  "is_defect": true,
  "detections": [{"label": "plastic_stone_metal", "confidence": 0.91, "bbox": [120.0, 80.0, 180.0, 140.0]}],
  "confidence": 0.91,
  "model_name": "kimchi-yolo11-exp001",
  "inference_ms": 85.3
}
```

| 코드 | 경우 | 응답 |
| --- | --- | --- |
| 400 | 이미지가 아님 | `{"detail": "이미지 파일이 아닙니다."}` |
| 413 | 10MB 초과 | `{"detail": "이미지는 10MB 이하만 올릴 수 있습니다."}` |
| 422 | `image` 필드 없음 | FastAPI 기본 입력 오류 형식 |

- DRF 가 같은 검사(이미지 · 10MB)를 먼저 하므로 보통은 200 만 옵니다. DRF 는 200 이 아닌 응답 · 연결 실패 · 30초 초과를 모두 AI 서버 장애(4-1 의 503)로 처리합니다.
- `file_name` · `width` · `height` 는 DRF 가 원본 기준으로 다시 채우므로 DRF 응답에는 원본 파일명 · 크기가 나갑니다.
- `confidence` 는 `NOT_DEFECT_CLASSES` 를 뺀 불량 클래스 박스 중 최고값, 없으면 0.0 입니다. ([01 기능정의서 4-1](../01_기능정의서.md))

---

## 검증

| API | 검증 ([06 · 1_실행검증](../06_실행검증및연결도/1_실행검증.md)) |
| --- | --- |
| 4-1 추론 | A1 (409) · A2 (기본 장치) · A3 (없는 장치 400), 9장 P1 ~ P7 (저장) |
| 4-2 장치 목록 | A6 (로그인 없이 401, v1.4 까지 403) · A8 (`can_turn_off`) |
| 4-3 켜기 / 끄기 | A4 (일반 사용자 403) · A5 (관리자 200) · A7 (웹 업로드 400) |
