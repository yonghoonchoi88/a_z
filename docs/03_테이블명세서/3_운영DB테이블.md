# 03-3. 운영 DB 테이블 명세

| 항목 | 내용 |
| --- | --- |
| 문서 | 03 테이블명세서 — [목차](README.md) |
| 버전 | v1.7 (옛 `07_테이블명세서.md` 1 ~ 6 · 10 · 11장을 옮김 · 내용은 v1.2.1 그대로) |
| 작성일 | 2026-12-07 |
| 기준 | `DRF/accounts`, `DRF/inspections`, `DRF/dashboard` 의 models.py 에서 추출 |
| DB | 현재 SQLite (개발용) · 운영 PostgreSQL 기준 자료형으로 표기 |
| 관련 문서 | [02 ERD](../02_ERD.md) · 5_Lakehouse · 6_DataMart (원본 · 마트 테이블) (옛 번호는 통합 10단계에서 새 문서 링크로 바뀜) |

---

- PK `id` 는 Django `BigAutoField` 로 자동 생성됩니다.
- FK 컬럼은 Django 필드 이름 뒤에 `_id` 가 붙어서 만들어집니다. (`user` → `user_id`)
- 시간은 `USE_TZ = True` 로 **UTC 저장, 한국시간(Asia/Seoul) 표시** 입니다.
- 레이크하우스 원본 테이블은 [5_Lakehouse](5_Lakehouse.md), 마트 2개는 [6_DataMart](6_DataMart.md) 에 있습니다. 제약조건 · 인덱스(7 · 8장)는 9개 테이블 전체입니다.

---

## 1. `accounts_user` — 회원

Grain: 회원 1명당 1줄 · Django `AbstractUser` 상속

| 컬럼명 | PostgreSQL 자료형 | 키 | NULL | 설명 |
| --- | --- | --- | --- | --- |
| id | BIGINT | PK | 불가 | 회원 번호 |
| username | VARCHAR(150) | UK | 불가 | 로그인 ID (중복 불가) |
| password | VARCHAR(128) |  | 불가 | 비밀번호 해시 (평문 저장 안 함) |
| date_joined | TIMESTAMP WITH TIME ZONE |  | 불가 | 가입 시각 |
| is_staff | BOOLEAN |  | 불가 | 관리자 화면 접근 권한 |
| is_superuser | BOOLEAN |  | 불가 | 최상위 관리자 |
| is_active | BOOLEAN |  | 불가 | 사용 가능 여부 |
| last_login | TIMESTAMP WITH TIME ZONE |  | 허용 | 마지막 로그인 (로그인 전 NULL) |
| first_name | VARCHAR(150) |  | 불가 | 미사용 (빈 문자열) |
| last_name | VARCHAR(150) |  | 불가 | 미사용 (빈 문자열) |
| email | VARCHAR(254) |  | 불가 | 미사용 (빈 문자열) |

- ERD에는 위 5개(id ~ is_staff)만 표시합니다.
- 권한용 연결 테이블 `accounts_user_groups`, `accounts_user_user_permissions` 는 Django가 자동 생성합니다.

---

## 2. `inspections_device` — 디바이스

Grain: 장치 1대당 1줄

| 컬럼명 | PostgreSQL 자료형 | 키 | NULL | 설명 |
| --- | --- | --- | --- | --- |
| id | BIGINT | PK | 불가 | 디바이스 번호 |
| code | VARCHAR(50) | UK | 불가 | 디바이스 코드 (예: `web-upload`) |
| name | VARCHAR(100) |  | 불가 | 이름 (예: 웹 업로드) |
| type | VARCHAR(20) |  | 불가 | `upload` / `camera` |
| created_at | TIMESTAMP WITH TIME ZONE |  | 불가 | 등록 시각 (자동) |
| is_device_on | BOOLEAN |  | 불가 | 지금 켜져 있는지 (기본 true). 관리자가 변경. **카메라만 false 가능** (CHECK) |

- 기본 데이터 : `web-upload`(upload), `camera-01`(camera) 은 데이터 마이그레이션 `inspections/0003_seed_devices_and_model` 로 자동 등록
- 웹 업로드 끄기 금지 : `inspections/0004_only_camera_can_turn_off` 가 꺼져 있던 비카메라 장치를 먼저 켠 뒤 CHECK 제약을 추가

---

## 3. `inspections_aimodel` — AI 모델

Grain: 모델 1개(model_key)당 1줄

| 컬럼명 | PostgreSQL 자료형 | 키 | NULL | 설명 |
| --- | --- | --- | --- | --- |
| id | BIGINT | PK | 불가 | AI 번호 |
| model_key | VARCHAR(100) | UK | 불가 | 모델 키. FastAPI `MODEL_NAME` 과 같은 값 (예: `kimchi-yolo11-exp001`, 데이터 마이그레이션으로 자동 등록) |
| name | VARCHAR(100) |  | 불가 | 모델 이름 (예: YOLO11 exp001 (final_best.pt)) |
| imgsz | INTEGER |  | 불가 | 추론 이미지 크기 (exp001 = 1280) |
| conf | DOUBLE PRECISION |  | 불가 | 확신도 기준점 0~1 (팀 기준 0.25) |
| created_at | TIMESTAMP WITH TIME ZONE |  | 불가 | 등록 시각 (자동) |

---

## 4. `inspections_inferenceattempt` — 추론 시도

Grain: 검사 요청 1회당 1줄 (성공 · 실패 모두)

| 컬럼명 | PostgreSQL 자료형 | 키 | NULL | 설명 |
| --- | --- | --- | --- | --- |
| id | BIGINT | PK | 불가 | 추론 번호 |
| user_id | BIGINT | FK → accounts_user.id | 불가 | 요청한 회원 |
| device_id | BIGINT | FK → inspections_device.id | 불가 | 이미지가 들어온 장치 |
| ai_model_id | BIGINT | FK → inspections_aimodel.id | 불가 | 사용한 모델 |
| is_device_on | BOOLEAN |  | 불가 | 검사 요청 순간의 장치 상태 (Device 에서 복사, 이후 불변) |
| file_name | VARCHAR(255) |  | 불가 | 업로드한 파일명 |
| status | VARCHAR(10) |  | 불가 | `SUCCESS` / `FAILED` |
| error_message | TEXT |  | 허용 | 실패 이유 (성공이면 NULL) |
| requested_at | TIMESTAMP WITH TIME ZONE |  | 불가 | 요청을 받은 시각 |

---

## 5. `inspections_inferenceresult` — 추론 결과

Grain: 성공한 추론 1회당 1줄 (실패하면 없음)

| 컬럼명 | PostgreSQL 자료형 | 키 | NULL | 설명 |
| --- | --- | --- | --- | --- |
| id | BIGINT | PK | 불가 | 결과 번호 |
| attempt_id | BIGINT | FK, UK → inspections_inferenceattempt.id | 불가 | 추론 시도 (1:1) |
| decision | VARCHAR(2) |  | 불가 | `OK` (이물 0개) / `NG` (이물 1개 이상) |
| confidence | DOUBLE PRECISION |  | 허용 | 이물 중 최고 확신도 0~1 (이물 0개면 NULL) |
| box_count | INTEGER (≥ 0) |  | 불가 | 검출 박스 개수 |
| inference_ms | DOUBLE PRECISION |  | 불가 | 모델 추론 시간 (ms, FastAPI 측정) |

---

## 6. `inspections_detectionbox` — 상세 결과

Grain: 검출된 이물 1개당 1줄

| 컬럼명 | PostgreSQL 자료형 | 키 | NULL | 설명 |
| --- | --- | --- | --- | --- |
| id | BIGINT | PK | 불가 | 박스 번호 |
| result_id | BIGINT | FK → inspections_inferenceresult.id | 불가 | 추론 결과 |
| label | VARCHAR(50) |  | 불가 | 클래스 이름 (7종, 04 데이터정의서 참고) |
| confidence | DOUBLE PRECISION |  | 불가 | 박스 확신도 0~1 |
| x1 | DOUBLE PRECISION |  | 불가 | 왼쪽 위 x (원본 이미지 픽셀) |
| y1 | DOUBLE PRECISION |  | 불가 | 왼쪽 위 y |
| x2 | DOUBLE PRECISION |  | 불가 | 오른쪽 아래 x |
| y2 | DOUBLE PRECISION |  | 불가 | 오른쪽 아래 y |

---

## 7. 제약조건

| 테이블 | 제약조건 이름 | 종류 | 내용 | 목적 |
| --- | --- | --- | --- | --- |
| inspections_device | (자동) | UNIQUE | code | 같은 장치 중복 등록 방지 |
| inspections_device | device_only_camera_can_turn_off | CHECK | type = 'camera' OR is_device_on = true | 웹 업로드는 끌 수 없음 (카메라만 켜고 끔) |
| inspections_aimodel | (자동) | UNIQUE | model_key | 같은 모델 중복 등록 방지 |
| inspections_aimodel | aimodel_conf_0_1 | CHECK | 0 ≤ conf ≤ 1 | 잘못된 기준점 방지 |
| inspections_inferenceattempt | attempt_status_valid | CHECK | status IN ('SUCCESS', 'FAILED') | 상태값 표준화 |
| inspections_inferenceresult | (자동) | UNIQUE | attempt_id | 시도 1건당 결과 1건 (1:1) |
| inspections_inferenceresult | result_decision_valid | CHECK | decision IN ('OK', 'NG') | 판정값 표준화 |
| inspections_inferenceresult | result_confidence_0_1 | CHECK | confidence IS NULL OR 0 ≤ confidence ≤ 1 | 잘못된 확신도 방지 |
| inspections_inferenceresult · dashboard_inspectionmart · dashboard_classmart | (자동) | CHECK | box_count ≥ 0 | 음수 개수 방지 (`PositiveIntegerField`) |
| inspections_detectionbox | box_confidence_0_1 | CHECK | 0 ≤ confidence ≤ 1 | 잘못된 확신도 방지 |
| dashboard_lakehouseraw | (자동) | UNIQUE | attempt_id | 시도 1건당 원본 1건 (1:1) |
| dashboard_inspectionmart | (자동) | UNIQUE | attempt_id | 시도 1건당 마트 1줄 (1:1) |
| dashboard_classmart | class_mart_unique_attempt_label | UNIQUE | (attempt_id, label) | 같은 검사에 같은 클래스는 1줄 |

- Django `choices` 는 화면 · 검증용이라 DB를 막아주지 않습니다. DB에서도 막기 위해 `CheckConstraint` 를 따로 걸었습니다.
- DRF serializer 와 관리자 화면 목록 편집은 DB 제약을 미리 검사하지 않습니다. 그래서 웹 업로드 끄기 규칙은 `Device.clean()`(관리자 화면 안내 문구)과 `DeviceSerializer.validate_is_device_on()`(API 400)에서도 같은 문장(`DEVICE_ONLY_CAMERA_MESSAGE`)으로 막습니다.

삭제 규칙 (`on_delete`)

| 부모 → 자식 | 규칙 | 동작 |
| --- | --- | --- |
| User · Device · AI Model → Inference Attempt | PROTECT | 검사 기록이 있으면 부모 삭제 불가 |
| Inference Attempt → Result · Raw · Mart · Class Mart | CASCADE | 시도를 지우면 함께 삭제 |
| Inference Result → Detection Box | CASCADE | 결과를 지우면 박스도 함께 삭제 |

---

## 8. 인덱스

| 테이블 | 컬럼 | 목적 |
| --- | --- | --- |
| inspections_inferenceattempt | requested_at | 날짜별 검사 이력 조회, 최신순 정렬 |
| inspections_inferenceattempt | user_id, device_id, ai_model_id | FK 조인 (자동 생성) |
| inspections_detectionbox | result_id | 결과별 박스 조회 (자동 생성) |
| dashboard_lakehouseraw | file_sha256 | 같은 이미지가 다시 들어왔는지 조회 |
| dashboard_inspectionmart | requested_at | 일별 · 기간별 통계 집계 |
| dashboard_classmart | requested_at | 기간별 클래스 통계 집계 |
| dashboard_classmart | (attempt_id, label) | UK 제약이 만드는 인덱스 (검사별 클래스 조회에도 사용) |
