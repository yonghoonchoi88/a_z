# 03-6. Data Mart 테이블 명세

| 항목 | 내용 |
| --- | --- |
| 문서 | 03 테이블명세서 — [목차](README.md) |
| 버전 | v1.7 (옛 `07_테이블명세서.md` 8 · 9장 + `08_DataMart설계서.md` 3 · 4장을 옮김 · 내용은 v1.2.1 그대로) |
| 작성일 | 2026-12-07 |
| 구현 | 테이블 `dashboard_inspectionmart` · `dashboard_classmart`, 함수 `dashboard/services.py` 의 `build_mart()` · `build_class_mart()` |
| 관련 문서 | [02 ERD 6장 Data Mart 구조](../02_ERD.md) · 4_KPI · 7_데이터매핑 3 · 4장 |

---

## 1. `dashboard_inspectionmart` — 검사 마트 (Mart)

Grain: 검사 요청 1회당 1줄 (실패 포함) · 통계 화면용으로 여러 테이블 값을 펼쳐 둔 테이블 · 출처는 [03 · 7_데이터매핑](7_데이터매핑.md)

| 컬럼명 | PostgreSQL 자료형 | 키 | NULL | 설명 |
| --- | --- | --- | --- | --- |
| id | BIGINT | PK | 불가 | 마트 번호 |
| attempt_id | BIGINT | FK, UK → inspections_inferenceattempt.id | 불가 | 추론 시도 (1:1) |
| requested_at | TIMESTAMP WITH TIME ZONE |  | 불가 | 요청 시각 |
| username | VARCHAR(150) |  | 불가 | 요청자 ID |
| device_code | VARCHAR(50) |  | 불가 | 디바이스 코드 |
| device_type | VARCHAR(20) |  | 불가 | 디바이스 타입 |
| is_device_on | BOOLEAN |  | 불가 | 검사 당시 장치 상태 (← 추론 시도) |
| model_key | VARCHAR(100) |  | 불가 | 모델 키 |
| conf_threshold | DOUBLE PRECISION |  | 불가 | 확신도 기준점 |
| status | VARCHAR(10) |  | 불가 | `SUCCESS` / `FAILED` |
| error_message | TEXT |  | 허용 | 실패 이유 (성공이면 NULL) |
| decision | VARCHAR(2) |  | 허용 | `OK` / `NG` (실패면 NULL) |
| max_confidence | DOUBLE PRECISION |  | 허용 | 최고 확신도 (실패 또는 박스 0개면 NULL) |
| min_confidence | DOUBLE PRECISION |  | 허용 | 최저 확신도 (실패 또는 박스 0개면 NULL) |
| avg_confidence | DOUBLE PRECISION |  | 허용 | 평균 확신도 = 박스 전체 평균 (실패 또는 박스 0개면 NULL) |
| box_count | INTEGER (≥ 0) |  | 허용 | 박스 개수 (실패면 NULL) |
| inference_ms | DOUBLE PRECISION |  | 허용 | 추론 시간 ms (실패면 NULL) |
| top_label | VARCHAR(50) |  | 허용 | 가장 많이 나온 클래스, 같으면 이름순 (실패 또는 박스 0개면 NULL) |

---

## 2. `dashboard_classmart` — 클래스별 마트 (Mart)

Grain: 검사 1회 × 검출된 클래스 1종당 1줄 · 박스가 있는 클래스만 줄이 생김 (실패 · 박스 0개면 0줄 → 모든 컬럼 NOT NULL) · 출처는 [03 · 7_데이터매핑](7_데이터매핑.md)

| 컬럼명 | PostgreSQL 자료형 | 키 | NULL | 설명 |
| --- | --- | --- | --- | --- |
| id | BIGINT | PK | 불가 | 클래스 마트 번호 |
| attempt_id | BIGINT | FK → inspections_inferenceattempt.id, UK(attempt_id, label) | 불가 | 추론 시도 (1:N) |
| requested_at | TIMESTAMP WITH TIME ZONE |  | 불가 | 요청 시각 (기간 필터용) |
| username | VARCHAR(150) |  | 불가 | 요청자 ID (사용자 필터용) |
| label | VARCHAR(50) | UK(attempt_id, label) | 불가 | 클래스 이름 (7종) |
| box_count | INTEGER (≥ 1) |  | 불가 | 그 클래스의 박스 개수 |
| max_confidence | DOUBLE PRECISION |  | 불가 | 그 클래스의 최고 확신도 |
| min_confidence | DOUBLE PRECISION |  | 불가 | 그 클래스의 최저 확신도 |
| avg_confidence | DOUBLE PRECISION |  | 불가 | 그 클래스의 평균 확신도 |

- `box_count` 는 줄이 있으면 항상 1 이상이지만, DB 제약은 `PositiveIntegerField` 의 0 이상입니다.

---

## 3. 컬럼 역할 (Dimension · Measure · 출처)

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

- `KST = zoneinfo.ZoneInfo("Asia/Seoul")` · 계산 규칙은 [03 · 4_KPI](4_KPI.md)를 따릅니다.
- 여러 검사의 평균을 낼 때는 `avg_confidence` 를 그냥 평균내지 않고 **박스 수로 가중**합니다. 박스 1개짜리 검사와 10개짜리 검사를 같은 무게로 보지 않기 위해서입니다.
