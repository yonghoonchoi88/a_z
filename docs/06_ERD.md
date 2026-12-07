# 06. ERD

> **v1.7: 이 문서는 [`02_ERD.md`](02_ERD.md) 로 옮겼습니다.** 고칠 때는 새 파일을 고칩니다. 이 파일은 통합 10단계에서 삭제합니다.

| 항목 | 내용 |
| --- | --- |
| 버전 | v1.2.1 (클래스별 마트 · 레이크하우스 계층 표시, 07 테이블명세서와 자료형 맞춤) |
| 작성일 | 2026-12-04 |
| 원본 | [Lucidchart ERD](https://lucid.app/lucidchart/d7021a7f-08ac-4d83-834f-14f465c291a7/edit) |
| 구현 | `DRF/accounts/models.py` (User), `DRF/inspections/models.py` (검사 5개), `DRF/dashboard/models.py` (원본 · 마트 2개) |

---

## 1. 전체 ERD

![ERD v1.2](images/erd_v1.2.png)

| 색 | 구분 | 테이블 |
| --- | --- | --- |
| 파랑 | 기준 정보 (먼저 등록, 계속 재사용) | User, Device, AI Model |
| 주황 | 중심 테이블 | Inference Attempt |
| 초록 | 추론 결과 | Inference Result, Detection Box |
| 보라 | 레이크하우스 원본 (Bronze) | Lakehouse Raw |
| 청록 | 데이터 마트 (Mart) | Inspection Mart, Class Mart |

- User 는 Django `AbstractUser` 를 상속합니다. ERD에는 주요 컬럼 5개만 표시하고 나머지 기본 컬럼(last_login, email 등)은 생략했습니다. 전체 컬럼은 07 테이블명세서에 있습니다.
- 모든 선은 **PK 행 → FK 행** 으로 연결했습니다.
- 이 테이블들 사이로 데이터가 흘러가는 순서(저장 · 조회)는 12 데이터파이프라인에 있습니다.

---

## 2. 테이블 목록과 저장 단위(Grain)

| 테이블 | Django 앱 | DB 테이블명 | 한 줄의 의미 (Grain) |
| --- | --- | --- | --- |
| User (회원) | accounts | `accounts_user` | 회원 1명 |
| Device (디바이스) | inspections | `inspections_device` | 장치 1대 (웹 업로드도 "upload" 장치 1대) |
| AI Model (AI) | inspections | `inspections_aimodel` | 모델 1개 (`model_key` 기준) |
| Inference Attempt (추론 시도) | inspections | `inspections_inferenceattempt` | 검사 요청 1회 (성공·실패 모두 기록) |
| Inference Result (추론 결과) | inspections | `inspections_inferenceresult` | 성공한 추론 1회 |
| Detection Box (상세 결과) | inspections | `inspections_detectionbox` | 검출된 이물 1개 |
| Lakehouse Raw (레이크하우스 원본) | dashboard | `dashboard_lakehouseraw` | 업로드된 원본 이미지 1장 |
| Inspection Mart (검사 마트) | dashboard | `dashboard_inspectionmart` | 검사 요청 1회 (실패 포함, 통계용으로 펼친 한 줄) |
| Class Mart (클래스별 마트) | dashboard | `dashboard_classmart` | 검사 1회 × 검출된 클래스 1종 (박스가 있는 클래스만) |

앱 구성 (앱을 역할별로 먼저 나누고, 모델은 그 앱이 쓰는 곳에 둠 · 결정 이유는 01 기능요구사항 6장)

| 앱 | 역할 | 모델 |
| --- | --- | --- |
| accounts | 회원가입과 로그인 | User |
| inspections | 김치 사진을 받아 검사하고 기록을 남김 (검사 화면 `/`, 추론 API, 파일 검사, 검사 기록) | Device, AIModel, InferenceAttempt, InferenceResult, DetectionBox |
| ai_gateway | AI 서버(FastAPI)에 이미지를 보내고 결과를 받아옴 (통로) | 없음 |
| dashboard | 검사 데이터를 원본(Bronze) · 마트로 정리하고, 이미지 조회 · 기간 분석을 보여줌 | LakehouseRaw, InspectionMart, ClassMart |

---

## 3. 관계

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

---

## 4. 텍스트 ERD (GitHub에서 바로 보이는 버전)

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
        int imgsz
        float conf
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
        varchar device_type
        boolean is_device_on "← 추론 시도"
        varchar model_key
        float conf_threshold
        varchar status
        text error_message "NULL"
        varchar decision "NULL"
        float max_confidence "NULL"
        float min_confidence "NULL"
        float avg_confidence "NULL"
        int box_count "NULL"
        float inference_ms "NULL"
        varchar top_label "NULL"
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

## 5. 설계 포인트 (발표용)

| 질문 | 답 |
| --- | --- |
| 왜 추론 시도와 추론 결과를 나눴나요? | 요청 상태(성공/실패)와 판정 결과(OK/NG)는 다른 정보입니다. 실패한 요청은 결과가 없으므로 "시도 5건, 결과 4건" 이 될 수 있습니다. |
| 왜 상세 결과를 따로 뒀나요? | 검사 1건에 이물이 여러 개 나올 수 있습니다. 검사 수와 이물 수를 섞어 세지 않기 위해 1:N 으로 분리했습니다. |
| 왜 원본을 따로 뒀나요? | 원본 이미지(위치 · 해시 · 업로드 정보)를 결과와 분리해서, 나중에 재학습이나 재검사에 그대로 쓸 수 있게 했습니다. |
| 마트는 왜 FK 선이 1개뿐인가요? | 마트는 통계용으로 여러 테이블 값을 한 줄에 복사해 둔 테이블입니다. 기준은 추론 시도 1건이고, 다른 값은 "← 출처" 로 표시했습니다. (09 데이터매핑정의서) |
| `is_device_on` 이 왜 3곳에 있나요? | Device 는 **지금** 켜짐/꺼짐, 추론 시도는 **검사 순간**의 값, 마트는 그 값을 복사한 것입니다. 마트를 Device 에서 복사하면 나중에 장치를 다시 켰을 때 과거 기록이 바뀌므로 추론 시도에서 복사합니다. |
| 웹 업로드는 왜 끌 수 없나요? | 사람이 직접 올리는 통로라 끌 이유가 없고, 꺼 두면 웹 검사가 전부 막힙니다. Device 에 CHECK 제약(`type = camera` 이거나 `is_device_on = true`)을 걸어 DB 에서 막습니다. |
| 마트가 왜 2개인가요? | 화면이 묻는 질문의 단위가 두 가지입니다. "몇 번 검사했고 불량률은?" 은 **검사 1회**, "벌레류가 몇 개 나왔고 확신도는?" 은 **검사 × 클래스** 단위입니다. 한 테이블에 섞으면 검사 수가 클래스 수만큼 중복으로 세어집니다. 검사 마트에 클래스 칸(7종 × 4칸)을 붙이는 방법은 모델이 바뀔 때마다 컬럼을 고쳐야 해서 쓰지 않았습니다. |
| Bronze · Silver · Gold 는 어디 있나요? | 원본 = Bronze, 마트 2개 = Mart 입니다. Silver(정제)는 규칙 검사를 통과해 저장된 운영 테이블이 맡고, Gold(KPI 집계)는 조회 API 가 마트를 GROUP BY 해서 계산합니다. 데이터가 많아지면 Gold 집계 테이블을 추가합니다. (08 DataMart설계서 5장) |
| 같은 사진을 다시 올리면? | 새 검사입니다. 추론 시도가 1줄 더 생깁니다. 그래서 `file_sha256` 에 UK를 걸지 않았습니다. |
