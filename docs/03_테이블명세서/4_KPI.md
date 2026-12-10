# 03-4. KPI 정의

| 항목 | 내용 |
| --- | --- |
| 문서 | 03 테이블명세서 — [목차](README.md) |
| 버전 | v1.9 |
| 작성일 | 2026-12-09 |
| 계산 기준 테이블 | 검사 단위 = `dash_inspection_mart` (시도 1건당 1줄, 실패 포함) · 클래스 단위 = `dash_class_mart` (검사 × 클래스 1줄) |
| 사용처 | 기간 분석 화면 (본인 / 관리자는 회원 선택 · 전체), 이미지 1장 상세. 파이프라인은 [06 · 2-2_데이터파이프라인](../06_실행검증및연결도/2-2_데이터파이프라인.md) |
| 관련 문서 | [01 기능정의서](../01_기능정의서.md) 5장 · 6_DataMart · [04 API명세서 API-5-4](../04_API명세서/3_조회통계API.md) · [06 · 2-2_데이터파이프라인](../06_실행검증및연결도/2-2_데이터파이프라인.md) |

---

## 1. KPI 목록 (기간 분석)

"쓰는 기능" 은 [01 기능정의서](../01_기능정의서.md)의 ID 입니다. 기간 · 회원 조건은 2장 규칙을 따릅니다.

| KPI | 계산 방법 | 원본 데이터 (테이블.컬럼) | 단위 | 쓰는 기능 |
| --- | --- | --- | --- | --- |
| 전체 검사 요청 수 | 검사 마트 행 수 (실패 포함) | dash_inspection_mart.attempt_id | 건 | F-13 |
| 성공 검사 수 | `status = SUCCESS` 건수. 화면에는 "전체 N건 (성공 M건)" 으로 함께 표시 | dash_inspection_mart.status | 건 | F-13 |
| 정상 판정 수 | `decision = OK` 건수 | dash_inspection_mart.decision | 건 | F-13 |
| 불량 판정 수 | `decision = NG` 건수 | dash_inspection_mart.decision | 건 | F-13 |
| 작업 실패 수 | `status = FAILED` 건수 | dash_inspection_mart.status | 건 | F-13 |
| 장치 꺼짐 실패 수 | `status = FAILED` 이고 `is_device_on = False` 건수 | dash_inspection_mart.status, is_device_on | 건 | F-13 |
| AI 서버 장애 등 실패 수 | `status = FAILED` 이고 `is_device_on = True` 건수 | dash_inspection_mart.status, is_device_on | 건 | F-13 |
| 일별 검사 수 | **한국시간 날짜**별 전체 · OK · NG · 실패 건수 | dash_inspection_mart.requested_at, decision, status | 건 | F-13 |
| 검출 이물 수 | `box_count` 합계 | dash_inspection_mart.box_count | 개 | F-13 |
| **불량 판정률** | NG ÷ (OK + NG) × 100 | dash_inspection_mart.decision | % | F-14 |
| **작업 실패율** | FAILED ÷ 전체 검사 요청 × 100 | dash_inspection_mart.status | % | F-14 |
| **전체 평균 확신도** | 박스 가중 평균 = Σ(`avg_confidence` × `box_count`) ÷ Σ`box_count` (= 기간 안 모든 박스 확신도의 평균) | dash_inspection_mart.avg_confidence, box_count | % | F-14 |
| 평균 추론 시간 | `inference_ms` 평균 (실패 건 제외) | dash_inspection_mart.inference_ms | ms | F-14 |
| 이물 종류별 검출 수 | `label` 별 `box_count` 합계 | dash_class_mart.label, box_count | 개 | F-15 |
| 클래스별 평균 확신도 | `label` 별 Σ(`avg_confidence` × `box_count`) ÷ Σ`box_count` | dash_class_mart.label, avg_confidence, box_count | % | F-15 |
| 클래스별 최고 · 최저 확신도 | `label` 별 `max_confidence` 의 최댓값 · `min_confidence` 의 최솟값 | dash_class_mart.label, max_confidence, min_confidence | % | F-15 |
| 클래스 비율 | 이물 종류별 검출 수 ÷ 검출 이물 수 × 100 (화면에서 계산, 검출 이물 0개면 N/A) | dash_class_mart.label, box_count | % | F-15 |
| 장치별 검사 수 · 꺼짐 요청 수 | `device_code` 별 건수, 그중 `is_device_on = False` 건수 | dash_inspection_mart.device_code, is_device_on | 건 | F-23 (나중) |
| 모델별 검사 수 · 불량률 | `model_key` 별 건수 · 불량률 | dash_inspection_mart.model_key, decision | 건, % | F-23 (나중) |
| 회원별 검사 수 | `username` 별 건수 | dash_inspection_mart.username | 건 | F-23 (나중) |

- 기간 분석 KPI 는 **마트 2개만** 읽습니다. 검사 단위 = 검사 마트, 클래스 단위 = 클래스별 마트 ([02 ERD 6-2](../02_ERD.md))
- F-23 (장치 · 모델 · 회원별 현황)은 관리자 확장 기능으로, 계산식만 먼저 정해 둡니다.

---

## 2. 계산 규칙

| 규칙 | 내용 |
| --- | --- |
| 분모가 0 | 0% 가 아니라 **N/A (계산 불가)** 로 표시 |
| 불량률의 분모 | 판정이 난 건수(OK + NG). 실패한 시도는 넣지 않음 |
| 실패율의 분모 | 전체 검사 요청 수 |
| 평균 추론 시간 | 실패 건(NULL)은 빼고 평균. FastAPI가 잰 **모델 추론 시간**이고, DRF ↔ FastAPI HTTP 왕복 시간은 포함하지 않음 |
| 실패 원인 | 장치 꺼짐 실패는 AI 를 부르지 않았으므로 "AI 서버 품질" 지표(평균 추론 시간 등)와 섞지 않음. 장치 상태는 **검사 당시 값**(마트 `is_device_on`) 기준 |
| 날짜 기준 | DB는 UTC 저장 → 일별 통계는 **한국시간(Asia/Seoul)으로 바꾼 뒤** 날짜를 자름 (`TruncDate("requested_at", tzinfo=...)`) |
| 검사 수 vs 이물 수 | "불량 판정 수"(검사 단위)와 "검출 이물 수"(박스 단위)를 섞지 않음 |
| 소수점 | 비율은 소수 둘째 자리, 시간은 소수 첫째 자리까지 |
| 평균 확신도 | 여러 검사 · 클래스를 합칠 때 평균끼리 다시 평균내지 않고 **박스 수로 가중**. 박스 0개 · 실패 검사는 박스가 없으므로 자동으로 빠짐 |
| 확신도 표시 | 0~1 값을 % 로 바꿔 소수 둘째 자리까지 (0.7733 → 77.33%) |
| 기간 필터 | `from` · `to` 는 **한국시간 날짜**, 양쪽 날짜 포함. 둘 다 없으면 전체 기간 |
| 회원 범위 | 일반 사용자는 본인만. 관리자는 회원 1명 또는 전체 ([04 · 3_조회통계API 5-0](../04_API명세서/3_조회통계API.md) · F-21) |

---

## 3. 예시 (6번 개발 단계의 shell 테스트 데이터)

시도 #1 의 박스: plastic_stone_metal 0.91 · 0.77, insect 0.64

| 시도 | 상태 | 판정 | 박스 | 추론 시간 |
| --- | --- | --- | --- | --- |
| sample_ng.jpg | SUCCESS | NG | 3 | 85.3 ms |
| sample_ok.jpg | SUCCESS | OK | 0 | 79.1 ms |
| sample_fail.jpg | FAILED | - | - | - |

| KPI | 결과 | 계산 |
| --- | --- | --- |
| 전체 검사 요청 수 | 3건 | |
| 불량 판정률 | 50.0% | 1 ÷ (1 + 1) × 100 |
| 작업 실패율 | 33.33% | 1 ÷ 3 × 100 |
| 평균 추론 시간 | 82.2 ms | (85.3 + 79.1) ÷ 2 |
| 검출 이물 수 | 3개 | 3 + 0 |
| 전체 평균 확신도 | 77.33% | (0.91 + 0.77 + 0.64) ÷ 3. #2 는 박스 0개라 빠짐 |
| 클래스별 | plastic_stone_metal 2개 · 평균 84.00% · 최고 91.00% · 최저 77.00% / insect 1개 · 64.00% | 클래스별 마트 2줄 |

---

## 4. 이미지 1장 지표 (F-10 상세)

기간 분석이 아니라 **검사 1회**의 값입니다. 상세 화면은 박스 좌표가 필요해서 운영 테이블(추론 결과 · 상세 결과)을 읽고, 같은 계산식으로 화면에서 보여 줍니다.

| 지표 | 계산 방법 | 원본 데이터 | 실패 · 박스 0개일 때 |
| --- | --- | --- | --- |
| 판정 | OK / NG | insp_inference_result.decision | 실패면 "실패" + 실패 이유 (insp_inference_attempt.error_message) |
| 박스 수 | 박스 개수 | insp_inference_result.box_count | 0개면 0 |
| 이미지 최고 확신도 | 불량 박스 확신도 최댓값 (불량 박스 0개면 NULL · RF19) | insp_inference_result.confidence | 표시 안 함 (NULL) |
| 이미지 최저 · 평균 확신도 | 전체 박스 확신도 최솟값 · 평균 | insp_detection_box.confidence | 표시 안 함 (NULL) |
| 클래스별 개수 · 평균 · 최고 · 최저 확신도 | `label` 별로 묶어 개수 · 평균 · 최댓값 · 최솟값 | insp_detection_box.label, confidence | 표 없음 |
| 클래스 비율 | 클래스 개수 ÷ 박스 수 × 100 (화면에서 계산) | insp_detection_box.label | 표 없음 |

- 같은 검사의 값은 검사 마트(`max/min/avg_confidence`) · 클래스별 마트 값과 같아야 합니다. ([06 · 1-1_실행검증](../06_실행검증및연결도/1-1_실행검증.md) V10)
- 예시 (시도 #1): 판정 NG, 박스 3개, 최고 91.00% · 최저 64.00% · 평균 77.33%, plastic_stone_metal 2개 (평균 84.00% · 최고 91.00% · 최저 77.00%), insect 1개 (64.00%)

---

## 5. 주의

- **OK 비율이 높다고 AI 모델이 정확한 것은 아닙니다.** 모델 정확도(Precision · Recall · mAP)는 정답 라벨과 비교해야 알 수 있고, 이는 `kimchi/detection-model/reports/` 의 평가 결과로 따로 관리합니다.
- 알려진 약점: 병해 · 갈변(disease_browning)은 Final Model에서도 검출이 약합니다. 이물 종류별 통계를 볼 때 함께 표시하는 것이 좋습니다.
