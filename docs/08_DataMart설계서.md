# 08. Data Mart 설계서

> **v1.7: 이 문서는 옮겼습니다.** 1 · 2 · 5장 → [`02_ERD.md`](02_ERD.md) 5 · 6장, 3 · 4장 → [`03_테이블명세서/6_DataMart.md`](03_테이블명세서/6_DataMart.md). 이 파일은 통합 10단계에서 삭제합니다.

| 항목 | 내용 |
| --- | --- |
| 버전 | v1.2.1 (파이프라인 연결) |
| 작성일 | 2026-12-04 |
| 구현 | 테이블 `dashboard_inspectionmart` · `dashboard_classmart`, 함수 `dashboard/services.py` 의 `build_mart()` · `build_class_mart()` |

---

## 1. 운영 테이블과 마트의 차이

> v1.7: 1 · 2 · 5장은 [`02_ERD.md`](02_ERD.md) 5 · 6장으로 옮겼습니다. 3 · 4장은 통합 7단계에서 03 테이블명세서로 옮깁니다.

| 구분 | 운영 테이블 (추론 시도 · 결과 · 박스 …) | 마트 (검사 마트 · 클래스별 마트) |
| --- | --- | --- |
| 목적 | 서비스 운영 (저장 · 화면 표시) | 통계 · 분석 |
| 설계 방식 | 정규화 (중복 없이 나눠서 FK로 연결) | 비정규화 (필요한 값을 한 줄에 복사) |
| 조회 | 여러 테이블 JOIN | 마트 한 테이블만 읽음 (JOIN 없음) |
| 주요 질문 | "이번 검사의 결과는? (박스 위치까지)" | "이번 주 몇 건 검사했고 불량률은? 벌레류는 몇 개, 확신도는?" |
| 쓰는 화면 | 내 이미지 목록, 사진 1장 상세 (박스 그리기) | 기간 분석 (관리자는 회원 선택) |

---

## 2. 마트 정의

화면이 묻는 질문의 단위가 두 가지라서 마트도 단위(Grain)별로 2개입니다.

| 항목 | 검사 마트 `inspection_mart` | 클래스별 마트 `class_mart` |
| --- | --- | --- |
| 답하는 질문 | 몇 번 검사했나, OK/NG · 실패 비율, 평균 확신도, 추론 시간 | 클래스별로 몇 개 나왔나, 클래스별 최고 · 최저 · 평균 확신도 |
| 원본 데이터 | Inference Attempt, User, Device, AI Model, Inference Result, Detection Box | Inference Attempt, User, Detection Box |
| 저장 단위 (Grain) | **검사 요청 1회당 1줄 (실패 포함)** | **검사 1회 × 검출된 클래스 1종당 1줄** (실패 · 박스 0개면 0줄) |
| 분석 기준 (Dimension) | 날짜(`requested_at`), 장치(`device_code`, `device_type`, `is_device_on`), 모델(`model_key`), 회원(`username`), 상태(`status`), 판정(`decision`), 대표 이물(`top_label`) | 날짜(`requested_at`), 회원(`username`), 클래스(`label`) |
| 측정값 (Measure) | `box_count`, `max_confidence`, `min_confidence`, `avg_confidence`, `inference_ms` | `box_count`, `max_confidence`, `min_confidence`, `avg_confidence` |
| 생성 함수 | `build_mart(attempt)` (`update_or_create` 로 덮어씀) | `build_class_mart(attempt)` (그 시도의 줄을 지우고 다시 만듦) |
| 생성 시점 | 검사를 저장할 때 바로 (실시간, 7번부터) | 같음 |
| 검증 기준 | 마트 행 수 = 추론 시도 행 수, `box_count` 합 = 상세 결과 행 수 | `box_count` 합 = 상세 결과 행 수, 행 수 = (검사, 클래스) 종류 수 |

왜 한 테이블로 합치지 않았나

| 방법 | 문제 |
| --- | --- |
| 검사 마트에 클래스별 개수를 JSON(`label_counts`)으로 | 기간 동안 클래스별로 합치거나 확신도를 계산하기 어려움 (v1.1 에서 쓰다가 v1.2 에서 삭제) |
| 검사 × 클래스 1줄에 검사 단위 값(판정 · 실패 이유 …)까지 | 판정 · 평균 확신도가 클래스 수만큼 복사돼 검사 수가 중복으로 세어짐. 실패 · 박스 0개 검사는 label 이 NULL 인 줄을 따로 만들어야 함 |
| 검사 마트에 클래스 칸을 옆으로 (7종 × 4칸 = 28칸) | 클래스가 모델(`model_key`)에 따라 다를 수 있어 모델이 바뀔 때마다 컬럼 변경 · 마이그레이션 필요. 대부분 NULL |

교과와의 차이
- 교과의 기본 마트(`mart_daily`)는 **날짜 + 검사 종류별 1줄**(집계된 형태)입니다.
- 우리 마트는 **검사 1건(또는 검사 × 클래스)당 1줄**로, 교과의 Fact 테이블(FactInference)에 가깝습니다. 화면에서 기간과 회원을 마음대로 고르기 때문에, 미리 날짜별로 합쳐 두면 "user01 의 12월 1~3일" 같은 조회를 할 수 없습니다.
- 날짜별 집계는 조회할 때 GROUP BY 로 만듭니다. 데이터가 많아지면 집계 테이블(Gold)을 추가합니다. (11 설계변경이력의 다음 변경 후보)

---

## 3. 컬럼 명세

### 3-1. 검사 마트

| 컬럼명 | 역할 | 자료형 | 출처 |
| --- | --- | --- | --- |
| attempt_id | 기준 키 (1:1) | BIGINT | 추론 시도 |
| requested_at | Dimension: 날짜 | DATETIME | 추론 시도 |
| username | Dimension: 회원 | VARCHAR(150) | User |
| device_code | Dimension: 장치 | VARCHAR(50) | Device |
| device_type | Dimension: 장치 종류 | VARCHAR(20) | Device |
| is_device_on | Dimension: 검사 당시 장치 상태 (실패 원인 구분) | BOOLEAN | 추론 시도 |
| model_key | Dimension: 모델 | VARCHAR(100) | AI Model |
| conf_threshold | 참고: 당시 확신도 기준점 | FLOAT | AI Model |
| status | Dimension: 작업 상태 | VARCHAR(10) | 추론 시도 |
| error_message | 참고: 실패 이유 | TEXT | 추론 시도 |
| decision | Dimension: 판정 | VARCHAR(2) | 추론 결과 |
| max_confidence | Measure: 최고 확신도 | FLOAT | 추론 결과 |
| min_confidence | Measure: 최저 확신도 | FLOAT | 상세 결과 (집계) |
| avg_confidence | Measure: 평균 확신도 (박스 전체 평균) | FLOAT | 상세 결과 (집계) |
| box_count | Measure | INTEGER | 추론 결과 |
| inference_ms | Measure | FLOAT | 추론 결과 |
| top_label | Dimension: 대표 이물 | VARCHAR(50) | 상세 결과 (집계) |

### 3-2. 클래스별 마트

| 컬럼명 | 역할 | 자료형 | 출처 |
| --- | --- | --- | --- |
| attempt_id | 기준 키 (1:N) · UK(attempt_id, label) | BIGINT | 추론 시도 |
| requested_at | Dimension: 날짜 | DATETIME | 추론 시도 |
| username | Dimension: 회원 | VARCHAR(150) | User |
| label | Dimension: 클래스 · UK(attempt_id, label) | VARCHAR(50) | 상세 결과 |
| box_count | Measure | INTEGER | 상세 결과 (클래스별 개수) |
| max_confidence | Measure | FLOAT | 상세 결과 (클래스별 최고) |
| min_confidence | Measure | FLOAT | 상세 결과 (클래스별 최저) |
| avg_confidence | Measure | FLOAT | 상세 결과 (클래스별 평균) |

- 클래스별 마트는 기간 · 회원으로만 거르므로 장치 · 모델 컬럼은 넣지 않았습니다. 필요해지면 검사 마트처럼 추가합니다.

---

## 4. 마트로 만드는 통계 예시

| 통계 | ORM |
| --- | --- |
| 일별 검사 · 불량 · 실패 수 | `InspectionMart.objects.annotate(day=TruncDate("requested_at", tzinfo=KST)).values("day").annotate(total=Count("id"), ng=Count("id", filter=Q(decision="NG")), failed=Count("id", filter=Q(status="FAILED")))` |
| 장치별 검사 수 | `InspectionMart.objects.values("device_code").annotate(total=Count("id"))` |
| 모델별 평균 추론 시간 | `InspectionMart.objects.values("model_key").annotate(avg_ms=Avg("inference_ms"))` |
| 실패 원인별 건수 | `InspectionMart.objects.filter(status="FAILED").values("is_device_on").annotate(n=Count("id"))` |
| 대표 이물별 불량 건수 | `InspectionMart.objects.filter(decision="NG").values("top_label").annotate(n=Count("id"))` |
| 전체 평균 확신도 (박스 가중) | `InspectionMart.objects.aggregate(s=Sum(F("avg_confidence") * F("box_count")), n=Sum("box_count"))` → `s ÷ n` |
| 클래스별 개수 · 확신도 | `ClassMart.objects.values("label").annotate(boxes=Sum("box_count"), conf_sum=Sum(F("avg_confidence") * F("box_count")), max_conf=Max("max_confidence"), min_conf=Min("min_confidence"))` → 평균 = `conf_sum ÷ boxes` |

- `KST = zoneinfo.ZoneInfo("Asia/Seoul")` · 계산 규칙은 05 KPI정의서를 따릅니다.
- 여러 검사의 평균을 낼 때는 `avg_confidence` 를 그냥 평균내지 않고 **박스 수로 가중**합니다. 박스 1개짜리 검사와 10개짜리 검사를 같은 무게로 보지 않기 위해서입니다.

---

## 5. 레이크하우스 계층과의 관계

교과의 Bronze → Silver → Gold → Mart 에 우리 테이블을 대응하면 다음과 같습니다. 계층은 **그 데이터를 누가 읽느냐(역할)** 로 나눕니다.

| 계층 | 교과의 역할 | 우리 프로젝트 | 테이블 |
| --- | --- | --- | --- |
| Bronze (원본) | 들어온 그대로 적재 | `dashboard_lakehouseraw` + `media/raw/` 이미지 파일 (위치 · 해시 · 업로드 정보) | 있음 |
| Silver (정제 · 표준화) | 타입 정리, 결측 처리, 조인 가능한 형태 | 운영 테이블 (추론 시도 · 결과 · 박스). 저장 전에 serializer · 모델 제약으로 검사되고, 0개일 때 확신도 0.0 → NULL 같은 정리를 마침 | 따로 없음 |
| Gold (집계 · KPI) | 일자 · 장치 · 이물 종류별 집계 | 기간 분석 API 가 조회할 때 마트를 GROUP BY 해서 계산 | 따로 없음 |
| Mart (주제별 소비) | 대시보드가 바로 읽는 최종 테이블 | `dashboard_inspectionmart`, `dashboard_classmart` | 있음 |

- Silver · Gold 를 테이블로 두지 않은 이유: Silver 는 운영 테이블과 같은 데이터를 한 번 더 복사하는 셈이고, Gold 는 지금 데이터 양에서 조회할 때 계산해도 충분히 빠릅니다. 교과 그림처럼 "기존 ERD 는 그대로 두고 단계적으로 확장" 합니다.
- 교과 실습은 각 계층을 **파일**(jsonl · parquet)로 만들지만, 우리는 원본 · 마트를 **DB 테이블**로 두었습니다. 웹 서비스에서 바로 조회하기 위해서입니다.
- ERD 헤더에도 `Lakehouse Raw (Bronze · …)`, `Inspection Mart (Mart · …)`, `Class Mart (Mart · …)` 로 표시했습니다.
- 계층 사이로 데이터가 흐르는 순서는 12 데이터파이프라인 1장 그림에 있습니다.
