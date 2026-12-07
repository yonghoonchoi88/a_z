# 13. API 명세서

> **v1.7: 이 문서는 [`04_API명세서/`](04_API명세서/README.md) 로 옮겼습니다.** (README · 2_업무API · 3_조회통계API · 4_인증API · 5_접근권한) 고칠 때는 새 파일을 고칩니다. 이 파일은 통합 10단계에서 삭제합니다.

| 항목 | 내용 |
| --- | --- |
| 버전 | v1.6.2 (JWT 인증 · 실제 응답으로 확인 · 5-1 이미지 목록 페이지 나누기) |
| 작성일 | 2026-12-07 |
| 범위 | DRF API 12개 (모두 구현) + FastAPI 내부 API 2개 |
| 기준 | 상태 코드 · 오류 문장은 실제 코드에 요청을 보내 받은 그대로 (2026-12-04 실행, 인증 부분은 2026-12-07 JWT 로 다시 실행). 5-4 응답 예시는 10 데이터검증시나리오 9장 실행 결과 그대로. 그 밖의 성공 응답 값(파일명 · 크기 · 번호 등)은 예시 |
| 관련 문서 | 01 기능요구사항(F-ID) · 05 KPI정의서 · 12 데이터파이프라인(P · R 단계) · 10 데이터검증시나리오 · 14 JWT인증 |

상태 표시: ✅ 구현됨 (2026-12-04 · 7번 저장 연결과 조회 API 까지 · 2026-12-07 JWT 인증)

---

## 1. 공통 규칙

### 1-1. 주소 · 인증

| 항목 | 규칙 |
| --- | --- |
| 기본 주소 | DRF `http://127.0.0.1:8000` · FastAPI `http://127.0.0.1:8001` (DRF 만 호출, 외부 공개 안 함) |
| 인증 | **JWT** (Simple JWT). 로그인(3-2)이 `access` · `refresh` 토큰을 주고, 이후 요청은 `Authorization: Bearer <access>` 헤더로 보냄. `static/js/api.js` 가 모든 요청에 자동으로 붙임 (v1.5 · 14 JWT인증) |
| 토큰 | access 10분 · refresh 7일. 브라우저 localStorage `access_token` · `refresh_token` 에 저장 (교육용). access 가 만료돼 401 이면 api.js 가 refresh 로 새 access 를 받아 실패한 요청을 **1번만** 다시 보냄. 로그아웃은 API 없이 브라우저에서 토큰 2개 삭제 |
| CSRF | API 는 헤더 인증이라 CSRF 검사를 하지 않음. 관리자 화면(`/admin/`)은 세션 로그인 + CSRF 그대로. 메인 화면은 `csrftoken` 쿠키를 계속 심고 api.js 도 `X-CSRFToken` 을 계속 붙임 (CSRF 보호를 지우지 않음) |
| 권한 표기 | 누구나 = 로그인 없이 가능 · 로그인 = 로그인한 회원 · 관리자 = `is_staff = true` · 본인 · 관리자 = 그 검사를 한 회원 또는 관리자 |

- 권한은 각 앱 `views.py` 의 클래스(`APIView`)에 `permission_classes` 로 둡니다: 누구나 `AllowAny` · 로그인 `IsAuthenticated` · 관리자 `IsAdminUser`. 본인 · 관리자는 `IsAuthenticated` + 소유자 확인. (14 JWT인증 4장)

- **저장 전용 API 는 없습니다.** 검사 기록(시도 · 원본 이미지 · 결과 · 박스 · 마트 2개)은 추론 API(4-1) 안에서 한 트랜잭션으로 저장되고, 나머지 API 는 조회만 합니다. 쓰기 = 4-1 추론 · 4-3 장치 켜기/끄기 · 3장 회원, 검사 기록 읽기 = 5장 조회. (12 데이터파이프라인 2 · 3장)

### 1-2. 요청 · 응답 형식

| 항목 | 규칙 |
| --- | --- |
| 요청 본문 | JSON (`Content-Type: application/json`). 단, 추론 API 는 파일 때문에 `multipart/form-data` |
| 장치 켜기/끄기 | JSON 만 받음. form 형식으로 보내면 415 |
| 응답 본문 | JSON. 원본 이미지 파일 API 만 이미지 바이트 |
| 오류 응답 (일반) | `{"detail": "문장"}` |
| 오류 응답 (입력값) | `{"필드 이름": ["문장", ...]}` (필드가 여러 개면 모두) |
| 시간 | ISO 8601, 한국시간 `+09:00` 붙여서 (예: `2026-12-04T13:05:12.345678+09:00`). DB 는 UTC 저장 |
| 날짜 (조회 조건) | `YYYY-MM-DD` (한국시간 날짜) |
| 확신도 | 0 ~ 1 숫자. 조회 API 는 소수 넷째 자리까지 (0.7733). 화면에서 % 로 바꿈 (05 KPI 2장) |
| 비율 (`*_rate`) | % 숫자, 소수 둘째 자리 (50.0 → `50.0`). 분모가 0 이면 `null` (화면은 "N/A") |
| 값 없음 | `null` (0 이나 빈 문자열로 대신하지 않음) |

### 1-3. 상태 코드

| 코드 | 뜻 | 이 프로젝트에서 나오는 경우 |
| --- | --- | --- |
| 200 | 성공 | 조회 · 로그인(토큰 발급) · 토큰 재발급 · 추론 성공 · 장치 변경 |
| 201 | 만들어짐 | 회원가입 |
| 400 | 입력값 오류 | 필드 누락 · 형식 오류 · 이미지 아님 · 10MB 초과 · 없는 장치 · 웹 업로드 끄기 · 잘못된 조회 조건 |
| 401 | 인증 실패 | **토큰 없음 · 만료 · 잘못됨** · 아이디 / 비밀번호 틀림 · refresh 만료 (v1.5, 응답 헤더 `WWW-Authenticate: Bearer`) |
| 403 | 권한 없음 | 관리자 전용 · 남의 검사 · 남의 기록 조회 (로그인은 했지만 권한이 없음) |
| 404 | 없음 | 없는 장치 코드 · 없는 추론 번호 |
| 405 | 허용 안 된 메서드 | 예: 추론 API 에 GET |
| 409 | 상태 충돌 | 꺼진 장치로 추론 |
| 415 | 지원 안 하는 형식 | 장치 켜기/끄기에 JSON 이 아닌 본문 |
| 503 | 외부 서버 장애 | AI 서버 연결 실패 · 시간 초과 (30초) · 오류 응답 |

---

## 2. API 목록

| # | 메서드 | 주소 | 기능 | 권한 | 관련 기능 (01) | 파이프라인 (12) | 상태 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 3-1 | POST | `/accounts/api/signup/` | 회원가입 | 누구나 | F-01 | - | ✅ |
| 3-2 | POST | `/accounts/api/token/` | 로그인 (JWT 발급) | 누구나 | F-02 · F-17 | - | ✅ |
| 3-3 | POST | `/accounts/api/token/refresh/` | access 재발급 | 누구나 (refresh 토큰) | F-03 · F-17 | - | ✅ |
| 3-4 | GET | `/accounts/api/me/` | 내 정보 · 로그인 상태 확인 | 로그인 | F-03 | - | ✅ |
| 3-5 | GET | `/accounts/api/users/` | 회원 목록 (회원 선택용) | 관리자 | F-21 | R5 | ✅ |
| 4-1 | POST | `/inspections/api/inference/` | AI 추론 + 검사 기록 저장 | 로그인 | F-05 · F-06 · F-07 · F-20 | P1 ~ P10 | ✅ |
| 4-2 | GET | `/inspections/api/devices/` | 장치 목록 | 로그인 | F-18 · F-19 | - | ✅ |
| 4-3 | PATCH | `/inspections/api/devices/<code>/` | 장치 켜기 / 끄기 | 관리자 | F-19 | - | ✅ |
| 5-1 | GET | `/dashboard/api/images/` | 이미지 목록 | 로그인 | F-09 · F-21 | R1 | ✅ |
| 5-2 | GET | `/dashboard/api/images/<attempt_id>/` | 이미지 1장 상세 | 본인 · 관리자 | F-10 | R2 | ✅ |
| 5-3 | GET | `/dashboard/api/images/<attempt_id>/file/` | 원본 이미지 파일 | 본인 · 관리자 | F-10 · F-22 | R3 | ✅ |
| 5-4 | GET | `/dashboard/api/summary/` | 기간 분석 | 로그인 | F-13 · F-14 · F-15 · F-21 | R4 | ✅ |
| 6-1 | GET | `/health` (FastAPI) | AI 서버 상태 | 내부 | - | - | ✅ |
| 6-2 | POST | `/predict` (FastAPI) | 이물 검출 | 내부 (DRF 만) | F-05 | P4 | ✅ |

- 화면 주소 `GET /` (메인 화면)와 `GET /admin/` (관리자 화면)은 API 가 아니라 HTML 이라 이 문서에서 뺐습니다. (02 화면설계서)
- v1.4 까지의 세션 로그인 `POST /accounts/api/login/` · 로그아웃 `POST /accounts/api/logout/` 은 v1.5 에서 없앴습니다. (404) 로그아웃은 브라우저에서 토큰을 지웁니다. (14 JWT인증)

---

## 3. 회원 (`accounts`)

### 3-1. 회원가입 `POST /accounts/api/signup/` ✅

| 요청 필드 | 형식 | 필수 | 규칙 |
| --- | --- | --- | --- |
| username | 문자열 | O | 150자 이하, 중복 불가 |
| password | 문자열 | O | 4자 이상. 해시로만 저장, 응답에 넣지 않음 |

```json
// 요청
{"username": "user01", "password": "pw12345!"}

// 201
{"id": 2, "username": "user01", "message": "회원가입이 완료되었습니다."}
```

| 코드 | 경우 | 응답 |
| --- | --- | --- |
| 400 | 아이디 중복 | `{"username": ["이미 사용 중인 아이디입니다."]}` |
| 400 | 비밀번호 4자 미만 | `{"password": ["이 필드의 글자 수가 적어도 4 이상인지 확인하세요."]}` |
| 400 | 필드 누락 | `{"username": ["이 필드는 필수 항목입니다."], "password": ["이 필드는 필수 항목입니다."]}` |

### 3-2. 로그인 (JWT 발급) `POST /accounts/api/token/` ✅

Simple JWT 의 `TokenObtainPairView` 를 그대로 연결했습니다. (직접 작성한 코드 없음)

| 요청 필드 | 형식 | 필수 |
| --- | --- | --- |
| username | 문자열 | O |
| password | 문자열 | O |

```json
// 200
{"refresh": "eyJhbGciOiJIUzI1NiIs...", "access": "eyJhbGciOiJIUzI1NiIs..."}
```

| 코드 | 경우 | 응답 |
| --- | --- | --- |
| 401 | 아이디 · 비밀번호 틀림 · 비활성 회원 | `{"detail": "지정된 자격 증명에 해당하는 활성화된 사용자를 찾을 수 없습니다"}` |
| 400 | 필드 누락 | `{"username": ["이 필드는 필수 항목입니다."], "password": ["이 필드는 필수 항목입니다."]}` |

- 토큰 안에는 `token_type` · `user_id` · 만료 시각(`exp`)만 들어 있고 비밀번호는 없습니다. 서명만 되어 있고 암호화는 안 되어 있으니 민감한 정보를 넣지 않습니다.
- 화면(`login.js`)은 200 일 때만 두 토큰을 localStorage 에 저장하고, 이어서 3-4 로 사용자 이름 · `is_staff` 를 받습니다.

### 3-3. access 재발급 `POST /accounts/api/token/refresh/` ✅

Simple JWT 의 `TokenRefreshView`. access 가 만료(401)되면 `api.js` 가 자동으로 부릅니다.

```json
// 요청
{"refresh": "eyJhbGciOiJIUzI1NiIs..."}

// 200
{"access": "eyJhbGciOiJIUzI1NiIs..."}
```

| 코드 | 경우 | 응답 |
| --- | --- | --- |
| 401 | refresh 만료 | `{"detail": "Token is expired", "code": "token_not_valid"}` |
| 401 | refresh 가 잘못됨 | `{"detail": "Token is invalid", "code": "token_not_valid"}` |
| 401 | access 를 refresh 자리에 보냄 | `{"detail": "잘못된 토큰 타입입니다", "code": "token_not_valid"}` |
| 400 | `refresh` 누락 | `{"refresh": ["이 필드는 필수 항목입니다."]}` |

- 재발급도 401 이면 화면은 토큰 2개를 지우고 로그인 칸으로 돌아갑니다. 403 에서는 재발급하지 않습니다. (토큰 문제가 아니라 권한 문제)

### 3-4. 내 정보 · 로그인 상태 확인 `GET /accounts/api/me/` ✅

화면이 처음 열릴 때와 로그인 직후에 부릅니다. 토큰이 브라우저에 있어도 서버가 검증해야 로그인 상태로 봅니다.

```json
// 200
{"id": 2, "username": "user01", "is_staff": false}
```

| 코드 | 경우 | 응답 |
| --- | --- | --- |
| 401 | 토큰 없음 (또는 `Bearer ` 없이 토큰만) | `{"detail": "자격 인증 데이터가 제공되지 않았습니다."}` |
| 401 | access 만료 · 잘못됨 | `{"detail": "이 토큰은 모든 타입의 토큰에 대해 유효하지 않습니다", "code": "token_not_valid", "messages": [{"token_class": "AccessToken", "token_type": "access", "message": "Token is expired"}]}` (잘못된 토큰이면 `"Token is invalid"`) |

- v1.4 까지는 로그인 전에도 200 `{"is_authenticated": false}` 였습니다. v1.5 부터 토큰이 없으면 401 이고, 화면은 토큰이 없으면 아예 부르지 않습니다.

### 3-5. 회원 목록 `GET /accounts/api/users/` ✅

관리자가 이미지 목록 · 기간 분석에서 회원을 고를 때 씁니다. 아이디순.

```json
// 200
[
  {"id": 1, "username": "admin", "is_staff": true},
  {"id": 2, "username": "user01", "is_staff": false}
]
```

| 코드 | 경우 | 응답 |
| --- | --- | --- |
| 401 | 토큰 없음 (만료 · 잘못된 토큰은 3-4 의 `token_not_valid` 응답) | `{"detail": "자격 인증 데이터가 제공되지 않았습니다."}` |
| 403 | 일반 사용자 | `{"detail": "이 작업을 수행할 권한이 없습니다."}` |

---

## 4. 검사 (`inspections`)

### 4-1. AI 추론 `POST /inspections/api/inference/` ✅

`multipart/form-data` · `Authorization: Bearer` 필요 · 처리 순서와 저장은 12 데이터파이프라인 2 · 3장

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
- 저장되는 실패 이유는 응답 문장의 앞부분입니다: `"<장치 이름> 장치가 꺼져 있습니다."` · `"AI 서버에 연결할 수 없습니다."` (04 데이터정의서)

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

## 5. 조회 · 기간 분석 (`dashboard`) ✅

### 5-0. 조회 조건 (5-1 · 5-4 공통 쿼리 파라미터) ✅

| 파라미터 | 형식 | 기본값 | 규칙 |
| --- | --- | --- | --- |
| from | `YYYY-MM-DD` | 없음 (처음부터) | 한국시간 날짜. 이 날 00:00 부터 포함 |
| to | `YYYY-MM-DD` | 없음 (지금까지) | 한국시간 날짜. 이 날 23:59:59 까지 포함 |
| user | 회원 번호 또는 `all` | 본인 | 일반 사용자는 본인 번호만 가능. 관리자는 아무 회원 번호 또는 `all` |

- 값이 빈 파라미터(`?from=&to=`)는 보내지 않은 것으로 봅니다. 화면의 빈 입력칸을 그대로 보내도 됩니다.

| 코드 | 경우 | 응답 |
| --- | --- | --- |
| 400 | 날짜 형식 오류 | `{"from": ["날짜는 YYYY-MM-DD 형식이어야 합니다."]}` |
| 400 | 시작일이 종료일보다 늦음 | `{"to": ["종료일은 시작일과 같거나 뒤여야 합니다."]}` |
| 400 | 없는 회원 번호 · 숫자도 `all` 도 아님 (관리자) | `{"user": ["없는 회원입니다."]}` |
| 403 | 일반 사용자가 다른 회원 번호 또는 `all` | `{"detail": "다른 회원의 기록은 볼 수 없습니다."}` |
| 401 | 토큰 없음 (만료 · 잘못된 토큰은 3-4 의 `token_not_valid` 응답) | `{"detail": "자격 인증 데이터가 제공되지 않았습니다."}` |

### 5-1. 이미지 목록 `GET /dashboard/api/images/?from=&to=&user=&page=&page_size=` ✅

최신순. 실패한 검사도 포함합니다. 15건씩 페이지로 나눕니다. (v1.6.2) 읽는 테이블: 추론 시도 · 추론 결과 (12 R1)

```json
// 200
{
  "count": 4,
  "next": null,
  "previous": null,
  "results": [
    {
      "attempt_id": 4,
      "requested_at": "2026-12-04T13:05:12.345678+09:00",
      "username": "user01",
      "file_name": "t.jpg",
      "device_code": "web-upload",
      "is_device_on": true,
      "status": "FAILED",
      "error_message": "AI 서버에 연결할 수 없습니다.",
      "decision": null,
      "box_count": null
    },
    {
      "attempt_id": 1,
      "requested_at": "2026-12-04T13:01:02.123456+09:00",
      "username": "user01",
      "file_name": "kimchi.jpg",
      "device_code": "web-upload",
      "is_device_on": true,
      "status": "SUCCESS",
      "error_message": null,
      "decision": "NG",
      "box_count": 3
    }
  ]
}
```

- 화면 배지: `status = FAILED` → **실패** (이유 = `error_message`), `decision = OK` → 정상, `NG` → 이물 검출
- `count` 는 이 페이지가 아니라 조회 조건에 맞는 **전체** 건수입니다. 페이지 수 = `count ÷ page_size` 올림.
- `next` · `previous` 는 다음 · 이전 페이지 주소 (없으면 `null`). 화면은 이 주소 대신 `page` 번호로 요청합니다.

| 파라미터 | 형식 | 기본값 | 규칙 |
| --- | --- | --- | --- |
| page | 1 이상 정수 | 1 | 조회 조건(5-0)과 함께 보냄 |
| page_size | 정수 | 15 | 최대 50 (더 크게 보내도 50) |

| 코드 | 경우 | 응답 |
| --- | --- | --- |
| 404 | 없는 페이지 (`page=99`) · 숫자가 아님 (`page=abc`) | `{"detail": "페이지가 유효하지 않습니다."}` |

- 결과가 0건이어도 `page=1` 은 200 (`count: 0`, `results: []`) 입니다.
- 페이지 나누기 클래스: `dashboard/paginations.py` 의 `ImagePageNumberPagination` (수업 Django review 상품 목록 페이지네이션과 같은 방식). `settings.py` 의 `DEFAULT_PAGINATION_CLASS` 는 쓰지 않습니다. (`APIView` 에는 적용되지 않음 → view 안에서 직접 호출)

### 5-2. 이미지 1장 상세 `GET /dashboard/api/images/<attempt_id>/` ✅

읽는 테이블: 추론 시도 · 추론 결과 · 상세 결과 (12 R2) · 지표 계산은 05 KPI 4장

```json
// 200 (성공한 검사)
{
  "attempt_id": 1,
  "requested_at": "2026-12-04T13:01:02.123456+09:00",
  "username": "user01",
  "file_name": "kimchi.jpg",
  "file_url": "/dashboard/api/images/1/file/",
  "device_code": "web-upload",
  "is_device_on": true,
  "model_key": "kimchi-yolo11-exp001",
  "status": "SUCCESS",
  "error_message": null,
  "result": {
    "decision": "NG",
    "box_count": 3,
    "inference_ms": 85.3,
    "max_confidence": 0.91,
    "min_confidence": 0.64,
    "avg_confidence": 0.7733,
    "boxes": [
      {"label": "plastic_stone_metal", "confidence": 0.91, "x1": 120.0, "y1": 80.0, "x2": 180.0, "y2": 140.0},
      {"label": "plastic_stone_metal", "confidence": 0.77, "x1": 400.0, "y1": 300.0, "x2": 450.0, "y2": 360.0},
      {"label": "insect", "confidence": 0.64, "x1": 900.0, "y1": 500.0, "x2": 930.0, "y2": 520.0}
    ],
    "classes": [
      {"label": "plastic_stone_metal", "box_count": 2, "avg_confidence": 0.84, "max_confidence": 0.91, "min_confidence": 0.77},
      {"label": "insect", "box_count": 1, "avg_confidence": 0.64, "max_confidence": 0.64, "min_confidence": 0.64}
    ]
  }
}
```

- 실패한 검사는 `"status": "FAILED"`, `error_message` 에 이유, `"result": null` 입니다. 원본 이미지(`file_url`)는 실패해도 있습니다.
- 박스 0개 검사는 `box_count: 0`, 확신도 3개 `null`, `boxes` · `classes` 는 빈 목록입니다.
- `classes` 는 박스 많은 순 (같으면 이름순) 입니다. 같은 검사의 값은 검사 마트 · 클래스별 마트와 같습니다. (10 V10)

| 코드 | 경우 | 응답 |
| --- | --- | --- |
| 403 | 일반 사용자가 남의 검사 | `{"detail": "다른 회원의 기록은 볼 수 없습니다."}` |
| 404 | 없는 추론 번호 | `{"detail": "검사 기록을 찾을 수 없습니다."}` |

### 5-3. 원본 이미지 파일 `GET /dashboard/api/images/<attempt_id>/file/` ✅

| 항목 | 내용 |
| --- | --- |
| 응답 | 200, 이미지 바이트. `Content-Type` = 업로드 때 형식 (`raw_payload.content_type`, 없으면 파일 확장자로 판단) |
| 읽는 곳 | 레이크하우스 원본 `object_uri` → `DRF/media/raw/...` 파일 (12 R3) |
| 공개 주소 | `/media/...` 는 열지 않습니다. 이 API 로만 받습니다. (F-22) |

| 코드 | 경우 | 응답 |
| --- | --- | --- |
| 403 | 일반 사용자가 남의 검사 | `{"detail": "다른 회원의 기록은 볼 수 없습니다."}` |
| 404 | 없는 추론 번호 · 원본 기록이나 파일이 없음 | `{"detail": "원본 이미지를 찾을 수 없습니다."}` |

### 5-4. 기간 분석 `GET /dashboard/api/summary/?from=&to=&user=` ✅

읽는 테이블: 검사 마트 · 클래스별 마트만 (12 R4) · 계산식은 05 KPI 1 · 2장

```json
// 200 (예: 10 데이터검증시나리오 9장 P1 ~ P4 를 한 뒤)
{
  "from": "2026-12-04",
  "to": "2026-12-04",
  "user": {"id": 2, "username": "user01"},
  "inspection": {
    "total": 4,
    "success": 2,
    "ok": 0,
    "ng": 2,
    "failed": 2,
    "failed_device_off": 1,
    "failed_ai_server": 1,
    "box_count": 6
  },
  "rates": {
    "ng_rate": 100.0,
    "failed_rate": 50.0,
    "avg_confidence": 0.7733,
    "avg_inference_ms": 85.3
  },
  "daily": [
    {"date": "2026-12-04", "total": 4, "ok": 0, "ng": 2, "failed": 2}
  ],
  "classes": [
    {"label": "plastic_stone_metal", "box_count": 4, "avg_confidence": 0.84, "max_confidence": 0.91, "min_confidence": 0.77},
    {"label": "insect", "box_count": 2, "avg_confidence": 0.64, "max_confidence": 0.64, "min_confidence": 0.64}
  ]
}
```

| 응답 필드 | KPI (05 1장) | 쓰는 기능 |
| --- | --- | --- |
| from · to | 조회 기간 (안 보냈으면 `null`) | F-13 |
| user | 조회한 회원, 관리자가 전체를 보면 `"all"` | F-21 |
| inspection.total · success | 전체 검사 요청 수 · 성공 검사 수 | F-13 |
| inspection.ok · ng · failed | 정상 · 불량 판정 수 · 작업 실패 수 | F-13 |
| inspection.failed_device_off · failed_ai_server | 장치 꺼짐 실패 수 · AI 서버 장애 등 실패 수 | F-13 |
| inspection.box_count | 검출 이물 수 | F-13 |
| daily[] | 일별 검사 수 (한국시간 날짜, 검사가 있는 날만) | F-13 |
| rates.ng_rate · failed_rate | 불량 판정률 · 작업 실패율 (%) | F-14 |
| rates.avg_confidence | 전체 평균 확신도 (박스 가중, 0 ~ 1) | F-14 |
| rates.avg_inference_ms | 평균 추론 시간 (ms, 소수 첫째 자리) | F-14 |
| classes[] | 이물 종류별 검출 수 · 클래스별 평균 · 최고 · 최저 확신도 (박스 많은 순) | F-15 |

- 검사가 0건이면 개수는 0, 비율 · 평균은 `null`, `daily` · `classes` 는 빈 목록입니다.
- 오류는 5-0 과 같습니다.
- 장치 · 모델 · 회원별 현황(F-23)은 나중에 이 API 에 필드를 추가하거나 별도 API 로 만듭니다.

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
- `confidence` 는 `NOT_DEFECT_CLASSES` 를 뺀 불량 클래스 박스 중 최고값, 없으면 0.0 입니다. (03 데이터기준정의서 3장)

---

## 7. 검증 대응

| API | 검증 (10 데이터검증시나리오) |
| --- | --- |
| 4-1 추론 | A1 (409) · A2 (기본 장치) · A3 (없는 장치 400), 9장 P1 ~ P7 (저장) |
| 4-2 장치 목록 | A6 (로그인 없이 401, v1.4 까지 403) · A8 (`can_turn_off`) |
| 4-3 켜기 / 끄기 | A4 (일반 사용자 403) · A5 (관리자 200) · A7 (웹 업로드 400) |
| 3-1 ~ 3-4 회원 · JWT | 이 문서의 응답 예시 (2026-12-07 실행) · 10 데이터검증시나리오 12장 J1 ~ J12 |
| 3-5 · 5-1 ~ 5-4 조회 | 10장 Q1 ~ Q13 |
