# 02. ERD

| 항목 | 내용 |
| --- | --- |
| 버전 | v1.9 |
| 작성일 | 2026-12-09 |
| 원본 | [Lucidchart ERD](https://lucid.app/lucidchart/d7021a7f-08ac-4d83-834f-14f465c291a7/edit) |
| 구현 | `DRF/accounts/models.py` (User), `DRF/inspections/models.py` (검사 5개), `DRF/dashboard/models.py` (원본 · 마트 2개) |
| 관련 문서 | [docs 안내](README.md) · [01 기능정의서](01_기능정의서.md) · 03 테이블명세서(컬럼 · 제약조건 · 마트 컬럼) · [03 · 7_데이터매핑](03_테이블명세서/7_데이터매핑.md) · [06 · 2-2_데이터파이프라인](06_실행검증및연결도/2-2_데이터파이프라인.md) |

- ERD 는 v1.2 이후 v1.8 까지 바뀌지 않았습니다. (v1.3 ~ v1.8 은 API · 화면 · 인증 · AI 서빙 변경)
- v1.9: 쓰지 않는 컬럼 5개 삭제 (7-1), 테이블 이름을 `앱약어_낱말` 로 바꿈 (`insp_inference_attempt` · `dash_inspection_mart` · `acc_user` 등, [07 공통개발규약 9-2](07_공통개발규약.md) · 마이그레이션 `0006_rename_models_tables` 등). 이 문서의 엔티티 이름(대문자)은 논리 이름이라 그대로입니다. 4장 물리 ERD 그림과 Lucidchart 원본도 v1.9 로 다시 그렸습니다. (상자 제목 = DB 테이블 이름, 괄호 = 논리 이름 · 지운 컬럼 없음. v1.2 그림은 `images/erd_v1.2.png` 에 남겨 둠)

---

## 1. 엔티티 목록

| 테이블 | Django 앱 | DB 테이블명 | 한 줄의 의미 (Grain) |
| --- | --- | --- | --- |
| User (회원) | accounts | `acc_user` | 회원 1명 |
| Device (디바이스) | inspections | `insp_device` | 장치 1대 (웹 업로드도 "upload" 장치 1대) |
| AI Model (AI) | inspections | `insp_ai_model` | 모델 1개 (`model_key` 기준) |
| Inference Attempt (추론 시도) | inspections | `insp_inference_attempt` | 검사 요청 1회 (성공·실패 모두 기록) |
| Inference Result (추론 결과) | inspections | `insp_inference_result` | 성공한 추론 1회 |
| Detection Box (상세 결과) | inspections | `insp_detection_box` | 검출된 이물 1개 |
| Lakehouse Raw (레이크하우스 원본) | dashboard | `dash_lakehouse_raw` | 업로드된 원본 이미지 1장 |
| Inspection Mart (검사 마트) | dashboard | `dash_inspection_mart` | 검사 요청 1회 (실패 포함, 통계용으로 펼친 한 줄) |
| Class Mart (클래스별 마트) | dashboard | `dash_class_mart` | 검사 1회 × 검출된 클래스 1종 (박스가 있는 클래스만) |

앱 구성 (앱을 역할별로 먼저 나누고, 모델은 그 앱이 쓰는 곳에 둠 · 결정 이유는 [06 · 3_코드구조 4장](06_실행검증및연결도/3_코드구조.md))

| 앱 | 역할 | 모델 |
| --- | --- | --- |
| accounts | 회원가입과 로그인 | User |
| inspections | 김치 사진을 받아 검사하고 기록을 남김 (검사 화면 `/`, 추론 API, 파일 검사, 검사 기록) | InspDevice, InspAIModel, InspInferenceAttempt, InspInferenceResult, InspDetectionBox |
| ai_gateway | AI 서버(FastAPI)에 이미지를 보내고 결과를 받아옴 (통로) | 없음 |
| dashboard | 검사 데이터를 원본(Bronze) · 마트로 정리하고, 이미지 조회 · 기간 분석을 보여줌 | DashLakehouseRaw, DashInspectionMart, DashClassMart |

---

## 2. 개념 ERD

테이블 사이의 **관계만** 보여 줍니다. (컬럼 없음)

```mermaid
erDiagram
    USER ||--o{ INFERENCE_ATTEMPT : "검사 요청"
    DEVICE ||--o{ INFERENCE_ATTEMPT : "촬영 · 업로드"
    AI_MODEL ||--o{ INFERENCE_ATTEMPT : "추론"
    INFERENCE_ATTEMPT ||--o| INFERENCE_RESULT : "성공하면 결과"
    INFERENCE_RESULT ||--o{ DETECTION_BOX : "이물 0 ~ N개"
    INFERENCE_ATTEMPT ||--o| LAKEHOUSE_RAW : "원본 보관"
    INFERENCE_ATTEMPT ||--o| INSPECTION_MART : "통계 1줄"
    INFERENCE_ATTEMPT ||--o{ CLASS_MART : "클래스별 통계"
```

| 엔티티 | 뜻 | 구분 |
| --- | --- | --- |
| USER | 회원 | 기준 정보 |
| DEVICE | 검사 장치 (웹 업로드 · 카메라) | 기준 정보 |
| AI_MODEL | AI 모델 | 기준 정보 |
| INFERENCE_ATTEMPT | 추론 시도 (검사 요청 1회, 실패 포함) | 중심 |
| INFERENCE_RESULT | 추론 결과 (성공한 검사의 판정) | 결과 |
| DETECTION_BOX | 상세 결과 (이물 1개) | 결과 |
| LAKEHOUSE_RAW | 레이크하우스 원본 (Bronze) | 원본 |
| INSPECTION_MART · CLASS_MART | 검사 마트 · 클래스별 마트 | 마트 |

---

## 3. 논리 ERD

엔티티 · 속성 · 키(PK · FK · UK) · 관계입니다.

### 3-1. 관계

| 부모 (PK) | 자식 (FK) | 관계 | 선 끝 표시 | 이유 |
| --- | --- | --- | --- | --- |
| User.id | Inference Attempt.user_id | 1 : N | ‖ — ○< | 회원 1명이 여러 번 검사 요청 |
| Device.id | Inference Attempt.device_id | 1 : N | ‖ — ○< | 장치 1대에서 여러 번 검사 |
| AI Model.id | Inference Attempt.ai_model_id | 1 : N | ‖ — ○< | 모델 1개로 여러 번 추론 |
| Inference Attempt.id | Inference Result.attempt_id | 1 : 0..1 | ‖ — ○\| | 실패하면 결과가 없음 |
| Inference Result.id | Detection Box.result_id | 1 : N | ‖ — ○< | 결과 1건에 이물 0~N개 |
| Inference Attempt.id | Lakehouse Raw.attempt_id | 1 : 0..1 | ‖ — ○\| | 업로드 1번에 이미지 1장. 저장 실패 시 없을 수 있음 |
| Inference Attempt.id | Inspection Mart.attempt_id | 1 : 0..1 | ‖ — ○\| | 시도 1건당 마트 1줄 |
| Inference Attempt.id | Class Mart.attempt_id | 1 : N | ‖ — ○< | 시도 1건에 검출된 클래스 종류만큼 (실패 · 박스 0개면 0줄) |

- 1:1 관계(결과 · 원본 · 마트)는 자식 쪽 `attempt_id` 에 **FK + UK** 를 함께 걸어서 만듭니다. Django에서는 `OneToOneField` 입니다.
- 클래스별 마트는 `attempt_id` + `label` 두 컬럼을 묶어서 UK 입니다. (같은 검사에 같은 클래스는 1줄) ERD 에서는 두 컬럼에 모두 UK 로 표시했습니다.
- 모든 FK 는 NOT NULL 입니다. 부모 없이 자식만 생기는 경우는 없습니다.

### 3-2. 속성 (텍스트 ERD, GitHub 에서 바로 보이는 버전)

```mermaid
erDiagram
    USER ||--o{ INFERENCE_ATTEMPT : requests
    DEVICE ||--o{ INFERENCE_ATTEMPT : captures
    AI_MODEL ||--o{ INFERENCE_ATTEMPT : predicts
    INFERENCE_ATTEMPT ||--o| INFERENCE_RESULT : result
    INFERENCE_RESULT ||--o{ DETECTION_BOX : boxes
    INFERENCE_ATTEMPT ||--o| LAKEHOUSE_RAW : raw
    INFERENCE_ATTEMPT ||--o| INSPECTION_MART : mart
    INFERENCE_ATTEMPT ||--o{ CLASS_MART : class_mart

    USER {
        bigint id PK
        varchar username UK
        varchar password
        datetime date_joined
        boolean is_staff
    }
    DEVICE {
        bigint id PK
        varchar code UK
        varchar name
        varchar type "upload / camera"
        datetime created_at
        boolean is_device_on "지금 상태, 카메라만 false 가능"
    }
    AI_MODEL {
        bigint id PK
        varchar model_key UK
        varchar name
        datetime created_at
    }
    INFERENCE_ATTEMPT {
        bigint id PK
        bigint user_id FK
        bigint device_id FK
        bigint ai_model_id FK
        boolean is_device_on "검사 당시"
        varchar file_name
        varchar status "SUCCESS / FAILED"
        text error_message "NULL"
        datetime requested_at
    }
    INFERENCE_RESULT {
        bigint id PK
        bigint attempt_id FK,UK
        varchar decision "OK / NG"
        float confidence "NULL"
        int box_count
        float inference_ms
    }
    DETECTION_BOX {
        bigint id PK
        bigint result_id FK
        varchar label
        float confidence
        float x1
        float y1
        float x2
        float y2
    }
    LAKEHOUSE_RAW {
        bigint id PK
        bigint attempt_id FK,UK
        varchar object_uri
        varchar file_sha256 "64자"
        json raw_payload "업로드 요청 정보"
    }
    INSPECTION_MART {
        bigint id PK
        bigint attempt_id FK,UK
        datetime requested_at
        varchar username
        varchar device_code
        boolean is_device_on "← 추론 시도"
        varchar model_key
        varchar status
        text error_message "NULL"
        varchar decision "NULL"
        float max_confidence "NULL"
        float min_confidence "NULL"
        float avg_confidence "NULL"
        int box_count "NULL"
        float inference_ms "NULL"
    }
    CLASS_MART {
        bigint id PK
        bigint attempt_id FK "UK(attempt_id, label)"
        datetime requested_at
        varchar username
        varchar label "UK(attempt_id, label)"
        int box_count
        float max_confidence
        float min_confidence
        float avg_confidence
    }
```

---

## 4. 물리 ERD

실제 DB 의 자료형 · NULL 여부까지 그린 그림입니다. 컬럼별 제약조건 · 인덱스는 03 테이블명세서에 있습니다.

![물리 ERD v1.9](images/erd_v1.9.png)

- 상자 제목은 실제 DB 테이블 이름(`앱약어_낱말`, [07 공통개발규약 9-2](07_공통개발규약.md)), 괄호 안은 논리 이름입니다. 마트 컬럼 뒤 `← 추론 시도` 는 그 값을 가져온 테이블입니다.

| 색 | 구분 | 테이블 |
| --- | --- | --- |
| 파랑 | 기준 정보 (먼저 등록, 계속 재사용) | `acc_user` · `insp_device` · `insp_ai_model` |
| 주황 | 중심 테이블 | `insp_inference_attempt` |
| 초록 | 추론 결과 | `insp_inference_result` · `insp_detection_box` |
| 보라 | 레이크하우스 원본 (Bronze) | `dash_lakehouse_raw` |
| 청록 | 데이터 마트 (Mart) | `dash_inspection_mart` · `dash_class_mart` |

- User 는 Django `AbstractUser` 를 상속합니다. ERD에는 주요 컬럼 5개만 표시하고 나머지 기본 컬럼(last_login, email 등)은 생략했습니다. 전체 컬럼은 [03 · 3_운영DB테이블](03_테이블명세서/3_운영DB테이블.md)에 있습니다.
- 모든 선은 **PK 행 → FK 행** 으로 연결했습니다.
- 이 테이블들 사이로 데이터가 흘러가는 순서(저장 · 조회)는 [06 · 2-2_데이터파이프라인](06_실행검증및연결도/2-2_데이터파이프라인.md)에 있습니다.

---

## 5. Lakehouse 데이터 구조

레이크하우스의 Bronze → Silver → Gold → Mart 계층에 우리 테이블을 대응하면 다음과 같습니다. 계층은 **그 데이터를 누가 읽느냐(역할)** 로 나눕니다.

| 계층 | 계층의 역할 | 우리 프로젝트 | 테이블 |
| --- | --- | --- | --- |
| Bronze (원본) | 들어온 그대로 적재 | `dash_lakehouse_raw` + `media/raw/` 이미지 파일 (위치 · 해시 · 업로드 정보) | 있음 |
| Silver (정제 · 표준화) | 타입 정리, 결측 처리, 조인 가능한 형태 | 운영 테이블 (추론 시도 · 결과 · 박스). 저장 전에 serializer · 모델 제약으로 검사되고, 0개일 때 확신도 0.0 → NULL 같은 정리를 마침 | 따로 없음 |
| Gold (집계 · KPI) | 일자 · 장치 · 이물 종류별 집계 | 기간 분석 API 가 조회할 때 마트를 GROUP BY 해서 계산 | 따로 없음 |
| Mart (주제별 소비) | 대시보드가 바로 읽는 최종 테이블 | `dash_inspection_mart`, `dash_class_mart` | 있음 |

- Silver · Gold 를 테이블로 두지 않은 이유: Silver 는 운영 테이블과 같은 데이터를 한 번 더 복사하는 셈이고, Gold 는 지금 데이터 양에서 조회할 때 계산해도 충분히 빠릅니다. 기존 ERD 는 그대로 두고 필요할 때 단계적으로 확장합니다.
- 일반적인 레이크하우스는 각 계층을 **파일**(jsonl · parquet)로 두지만, 우리는 원본 · 마트를 **DB 테이블**로 두었습니다. 웹 서비스에서 바로 조회하기 위해서입니다.
- ERD 헤더에도 `Lakehouse Raw (Bronze · …)`, `Inspection Mart (Mart · …)`, `Class Mart (Mart · …)` 로 표시했습니다.
- 계층 사이로 데이터가 흐르는 순서는 [06 · 2-2_데이터파이프라인 3장](06_실행검증및연결도/2-2_데이터파이프라인.md) 그림에 있습니다.

---

## 6. Data Mart 구조

### 6-1. 운영 테이블과 마트의 차이

| 구분 | 운영 테이블 (추론 시도 · 결과 · 박스 …) | 마트 (검사 마트 · 클래스별 마트) |
| --- | --- | --- |
| 목적 | 서비스 운영 (저장 · 화면 표시) | 통계 · 분석 |
| 설계 방식 | 정규화 (중복 없이 나눠서 FK로 연결) | 비정규화 (필요한 값을 한 줄에 복사) |
| 조회 | 여러 테이블 JOIN | 마트 한 테이블만 읽음 (JOIN 없음) |
| 주요 질문 | "이번 검사의 결과는? (박스 위치까지)" | "이번 주 몇 건 검사했고 불량률은? 벌레류는 몇 개, 확신도는?" |
| 쓰는 화면 | 내 이미지 목록, 사진 1장 상세 (박스 그리기) | 기간 분석 (관리자는 회원 선택) |

### 6-2. 마트 정의

화면이 묻는 질문의 단위가 두 가지라서 마트도 단위(Grain)별로 2개입니다.

| 항목 | 검사 마트 `inspection_mart` | 클래스별 마트 `class_mart` |
| --- | --- | --- |
| 답하는 질문 | 몇 번 검사했나, OK/NG · 실패 비율, 평균 확신도, 추론 시간 | 클래스별로 몇 개 나왔나, 클래스별 최고 · 최저 · 평균 확신도 |
| 원본 데이터 | Inference Attempt, User, Device, AI Model, Inference Result, Detection Box | Inference Attempt, User, Detection Box |
| 저장 단위 (Grain) | **검사 요청 1회당 1줄 (실패 포함)** | **검사 1회 × 검출된 클래스 1종당 1줄** (실패 · 박스 0개면 0줄) |
| 분석 기준 (Dimension) | 날짜(`requested_at`), 장치(`device_code`, `is_device_on`), 모델(`model_key`), 회원(`username`), 상태(`status`), 판정(`decision`) | 날짜(`requested_at`), 회원(`username`), 클래스(`label`) |
| 측정값 (Measure) | `box_count`, `max_confidence`, `min_confidence`, `avg_confidence`, `inference_ms` | `box_count`, `max_confidence`, `min_confidence`, `avg_confidence` |
| 생성 함수 | `dash_build_mart(attempt)` (`update_or_create` 로 덮어씀) | `dash_build_class_mart(attempt)` (그 시도의 줄을 지우고 다시 만듦) |
| 생성 시점 | 검사를 저장할 때 바로 (실시간, 7번부터) | 같음 |
| 검증 기준 | 마트 행 수 = 추론 시도 행 수, `box_count` 합 = 상세 결과 행 수 | `box_count` 합 = 상세 결과 행 수, 행 수 = (검사, 클래스) 종류 수 |

왜 한 테이블로 합치지 않았나

| 방법 | 문제 |
| --- | --- |
| 검사 마트에 클래스별 개수를 JSON(`label_counts`)으로 | 기간 동안 클래스별로 합치거나 확신도를 계산하기 어려움 (v1.1 에서 쓰다가 v1.2 에서 삭제) |
| 검사 × 클래스 1줄에 검사 단위 값(판정 · 실패 이유 …)까지 | 판정 · 평균 확신도가 클래스 수만큼 복사돼 검사 수가 중복으로 세어짐. 실패 · 박스 0개 검사는 label 이 NULL 인 줄을 따로 만들어야 함 |
| 검사 마트에 클래스 칸을 옆으로 (7종 × 4칸 = 28칸) | 클래스가 모델(`model_key`)에 따라 다를 수 있어 모델이 바뀔 때마다 컬럼 변경 · 마이그레이션 필요. 대부분 NULL |

일반적인 집계 마트와의 차이
- 흔히 쓰는 일별 마트(`mart_daily`)는 **날짜 + 검사 종류별 1줄**(집계된 형태)입니다.
- 우리 마트는 **검사 1건(또는 검사 × 클래스)당 1줄**로, Fact 테이블(FactInference)에 가깝습니다. 화면에서 기간과 회원을 마음대로 고르기 때문에, 미리 날짜별로 합쳐 두면 "user01 의 12월 1~3일" 같은 조회를 할 수 없습니다.
- 날짜별 집계는 조회할 때 GROUP BY 로 만듭니다. 데이터가 많아지면 집계 테이블(Gold)을 추가합니다. (8장 다음 변경 후보)

- 마트 컬럼 명세와 통계 예시(ORM)는 [03 · 6_DataMart](03_테이블명세서/6_DataMart.md) (Data Mart 테이블 명세)에 있습니다.

---

## 7. 설계 포인트

| 질문 | 답 |
| --- | --- |
| 왜 추론 시도와 추론 결과를 나눴나요? | 요청 상태(성공/실패)와 판정 결과(OK/NG)는 다른 정보입니다. 실패한 요청은 결과가 없으므로 "시도 5건, 결과 4건" 이 될 수 있습니다. |
| 왜 상세 결과를 따로 뒀나요? | 검사 1건에 이물이 여러 개 나올 수 있습니다. 검사 수와 이물 수를 섞어 세지 않기 위해 1:N 으로 분리했습니다. |
| 왜 원본을 따로 뒀나요? | 원본 이미지(위치 · 해시 · 업로드 정보)를 결과와 분리해서, 나중에 재학습이나 재검사에 그대로 쓸 수 있게 했습니다. |
| 마트는 왜 FK 선이 1개뿐인가요? | 마트는 통계용으로 여러 테이블 값을 한 줄에 복사해 둔 테이블입니다. 기준은 추론 시도 1건이고, 다른 값은 "← 출처" 로 표시했습니다. ([03 · 7_데이터매핑](03_테이블명세서/7_데이터매핑.md)) |
| `is_device_on` 이 왜 3곳에 있나요? | Device 는 **지금** 켜짐/꺼짐, 추론 시도는 **검사 순간**의 값, 마트는 그 값을 복사한 것입니다. 마트를 Device 에서 복사하면 나중에 장치를 다시 켰을 때 과거 기록이 바뀌므로 추론 시도에서 복사합니다. |
| 웹 업로드는 왜 끌 수 없나요? | 사람이 직접 올리는 통로라 끌 이유가 없고, 꺼 두면 웹 검사가 전부 막힙니다. Device 에 CHECK 제약(`type = camera` 이거나 `is_device_on = true`)을 걸어 DB 에서 막습니다. |
| 마트가 왜 2개인가요? | 화면이 묻는 질문의 단위가 두 가지입니다. "몇 번 검사했고 불량률은?" 은 **검사 1회**, "벌레류가 몇 개 나왔고 확신도는?" 은 **검사 × 클래스** 단위입니다. 한 테이블에 섞으면 검사 수가 클래스 수만큼 중복으로 세어집니다. 검사 마트에 클래스 칸(7종 × 4칸)을 붙이는 방법은 모델이 바뀔 때마다 컬럼을 고쳐야 해서 쓰지 않았습니다. |
| Bronze · Silver · Gold 는 어디 있나요? | 원본 = Bronze, 마트 2개 = Mart 입니다. Silver(정제)는 규칙 검사를 통과해 저장된 운영 테이블이 맡고, Gold(KPI 집계)는 조회 API 가 마트를 GROUP BY 해서 계산합니다. 데이터가 많아지면 Gold 집계 테이블을 추가합니다. (5장) |
| 같은 사진을 다시 올리면? | 새 검사입니다. 추론 시도가 1줄 더 생깁니다. 그래서 `file_sha256` 에 UK를 걸지 않았습니다. |

### 7-1. v1.9 에서 지운 컬럼

코드 전체(views · serializers · services · JS · 관리자 화면 · KPI)에서 **읽는 곳이 없는 컬럼**을 찾아 지웠습니다. (마이그레이션 `inspections 0005` · `dashboard 0004`)

| 테이블 | 컬럼 | 지운 이유 |
| --- | --- | --- |
| AI 모델 | `imgsz` · `conf` (+ CHECK `aimodel_conf_0_1`) | 실제 추론은 FastAPI 설정값(`ai-server/main.py` 의 `IMGSZ` · `CONF`)을 씁니다. DB 값을 바꿔도 추론이 바뀌지 않아 오해를 만들고, 관리자 화면 표시 외에는 읽는 곳이 없었습니다. 추론 설정은 [04 · 2_업무API 6장](04_API명세서/2_업무API.md) 에 둡니다 |
| 검사 마트 | `device_type` | 저장만 하고 화면 · API · KPI 에서 읽지 않음. 장치 구분은 `device_code` 로 충분 |
| 검사 마트 | `conf_threshold` | AI 모델 `conf` 를 복사하던 값. 원본 컬럼이 없어졌고 읽는 곳도 없음 |
| 검사 마트 | `top_label` | 저장만 하고 읽지 않음. 클래스별 통계는 클래스별 마트가 맡음 |

- 회원 · 장치 · 모델의 `created_at`, 원본의 `file_sha256` 은 관리자 화면에서만 보이지만 **기록 · 무결성 확인용**이라 남겼습니다.

---

## 8. 다음 변경 후보 (검토 중)

- DB 전환 (SQLite → PostgreSQL) 은 2026-12-11 끝났습니다. 모델 코드는 그대로이고 `settings.py` 의 `DATABASES` 만 바뀌었습니다. ([06 · 5](06_실행검증및연결도/5_PostgreSQL전환.md))

| 후보 | 내용 | 이유 | 영향 범위 |
| --- | --- | --- | --- |
| Gold 집계 테이블 | `agg_daily_quality`(날짜 × 장치별 OK · NG · 실패 건수) 등 일별 집계 테이블 추가 | 지금은 조회할 때 마트를 GROUP BY 로 집계(데이터가 적어 충분히 빠름). 데이터가 많아져 기간 분석이 느려지면 추가 | 02 ERD · 03 테이블명세서 (4_KPI · 6_DataMart · 7_데이터매핑) |
| Bronze AI 응답 | 원본 테이블에 FastAPI 응답 JSON 그대로 저장 | 판정 규칙이 바뀌었을 때 AI 를 다시 부르지 않고 결과를 다시 만들 수 있음 | 02 ERD · models · 03 · 7_데이터매핑 |
| 판정값 | `UNKNOWN` 추가 여부 | 일반적인 판정 체계는 OK / NG / UNKNOWN. 이물 검출은 "판정 불가" 상황이 있는지 팀 확인 필요 | 01 기능정의서 4장 · models (CHECK) · 03 · 4_KPI |
| 모델 버전 | AI 모델에 `version` 컬럼 추가 | 같은 모델의 재학습 버전을 구분해야 할 때 | 02 ERD · models |


