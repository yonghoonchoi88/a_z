# 03-5. Lakehouse 데이터 명세

| 항목 | 내용 |
| --- | --- |
| 문서 | 03 테이블명세서 — [목차](README.md) |
| 버전 | v1.7 (옛 `07_테이블명세서.md` 7장을 옮김 · 내용은 v1.2.1 그대로, 2장은 새로) |
| 작성일 | 2026-12-07 |
| 관련 문서 | [02 ERD 5장 Lakehouse 데이터 구조](../02_ERD.md) · 1_데이터기준 3장 (저장 정책) · 7_데이터매핑 2장 (옛 번호는 통합 10단계에서 새 문서 링크로 바뀜) |

---

## 1. `dashboard_lakehouseraw` — 레이크하우스 원본 (Bronze)

Grain: 업로드된 원본 이미지 1장당 1줄

| 컬럼명 | PostgreSQL 자료형 | 키 | NULL | 설명 |
| --- | --- | --- | --- | --- |
| id | BIGINT | PK | 불가 | 원본 번호 |
| attempt_id | BIGINT | FK, UK → inspections_inferenceattempt.id | 불가 | 추론 시도 (1:1) |
| object_uri | VARCHAR(500) |  | 불가 | 원본 이미지 저장 위치 (이미지 자체는 DB에 넣지 않음) |
| file_sha256 | VARCHAR(64) |  | 불가 | 원본 파일 SHA-256 해시 (16진수 64자) |
| raw_payload | JSONB |  | 불가 | 업로드 요청 정보 그대로 (파일명, 크기, 형식 등) |

---

## 2. 계층별 저장 · 변환 기준

계층의 뜻과 교과와의 대응은 [02 ERD 5장](../02_ERD.md) 에 있습니다. 여기서는 어디에 무엇이 저장되는지만 정리합니다.

| 계층 | 저장 위치 | 무엇이 들어가나 | 변환 기준 (어디서) |
| --- | --- | --- | --- |
| Bronze (원본) | `media/raw/YYYY/MM/DD/<추론 번호>_<원래 파일명>` 파일 + `dashboard_lakehouseraw` | 업로드한 이미지 그대로 · 위치 · 해시 · 업로드 요청 정보 | 1_데이터기준 3장 (저장 정책) · 7_데이터매핑 2장 |
| Silver (정제) | 운영 테이블 (3_운영DB테이블 4 ~ 6장) | 검사된 시도 · 결과 · 박스 | 7_데이터매핑 1장 (FastAPI 응답 → 운영 테이블) |
| Gold (집계) | 테이블 없음 — 조회할 때 계산 | 기간 KPI | 4_KPI (계산식) · 6_DataMart 4장 (ORM) |
| Mart | `dashboard_inspectionmart` · `dashboard_classmart` | 통계용 한 줄 | 6_DataMart · 7_데이터매핑 3 · 4장 |
