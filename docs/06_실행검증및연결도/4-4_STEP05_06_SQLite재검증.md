# 06 · 4-4. 코드 리뷰 · 리팩토링 — STEP 05 SQLite 재검증 · STEP 06 전환 준비

| 항목 | 내용 |
| --- | --- |
| 목적 | 리팩토링이 끝난 코드를 **SQLite 그대로** 다시 전체 검증하고 (STEP 05), PostgreSQL 로 넘어가도 되는지 체크리스트로 판단합니다 (STEP 06) |
| 비교 기준 | 수정 전 = [4-1](4-1_코드리뷰리팩토링.md) 3장 STEP 01 결과 (커밋 `df95714` · 자동 테스트 55개) + v1.9 회귀 검증 N4 (화면) · N5 (실제 모델) ([1-2](1-2_인증화면AI검증.md)) |
| 장 번호 | 4-1 (1 ~ 4 · 6 · 7장) · 4-2 · 4-3 (5장) 에서 이어서 8장 · 9장 |
| 결과 표시 | **성공 / 실패 / 미검증 / 해당 없음** 넷 중 하나. 자동 테스트 · 실행으로 확인한 것만 성공이고, 코드를 읽고 맞다고 판단한 것은 성공으로 쓰지 않습니다 |

## 8. STEP 05 — SQLite 에서 다시 전체 기능을 검증한다

### 8-1. 확인한 연결 (실제 파일 · 함수)

```
AI 검사 버튼 ②          static/js/inference.js  insp_run_inference()
 → JavaScript 요청       static/js/api.js        api (axios · Bearer 토큰)
 → DRF URL               inspections/urls.py     insp/api/inference/  (API-4-1)
 → View                  inspections/views.py    InspInferenceView.post()
 → Serializer 입력 검증  inspections/serializers.py  InspInferenceRequestSerializer
 → 업무 함수             inspections/services.py insp_run_inference()
 → FastAPI 호출          ai_gateway/services.py  aig_analyze_image() → ai-server/main.py predict()
 → 추론 결과 검사 · 반환  aig_analyze_image() (확신도 0 ~ 1 · label 50자 · 모델 이름)
 → Django 업무 판정       inspections/services.py _insp_judge_inference()  (OK / NG)
 → Django ORM 저장        _insp_save_inference() · dashboard/services.py dash_save_raw() · dash_build_mart()  (transaction.atomic)
 → SQLite                 시도 · 결과 · 박스 · 원본 · 검사 마트 · 클래스 마트
 → DRF JSON               InspInferenceView 응답 → inference.js 판정 · 신뢰도 · 검출 목록
 → 기록 화면               dashboard.js → API-5-1 목록 · 5-2 상세 · 5-3 원본 파일 · 5-4 기간 분석
```

- ViewSet 은 쓰지 않고 `APIView` 입니다 (04 · 06 3_코드구조와 같음).
- 판정 값은 OK / NG 두 가지입니다. **UNKNOWN(판정 불가)은 설계에서 쓰지 않기로 했고** ([01 기능정의서](../01_기능정의서.md) 4장), AI 를 부르지 못했거나 응답이 잘못되면 판정 없이 시도 상태 `FAILED` 로 구분합니다.

### 8-2. 검증 결과 (수정 전 · 수정 후)

검증 번호는 `E` (07 9-4). 실행일 2026-12-10, 개발 PC.

| 번호 | 검증 항목 | 완료 기준 | 수정 전 (STEP 01 · v1.9) | 수정 후 (2026-12-10) | 상태 |
| --- | --- | --- | --- | --- | --- |
| E1 | 회원가입 · 로그인 | JWT 발급 · 재발급 · 내 정보 · 오류 응답이 04 API-3-1 ~ 3-5 와 같음 | `test_accounts.py` 15개 통과 · v1.9 N4 화면 | `test_accounts.py` 25개 통과 (가입 201 · 중복 / 규칙 / 전각 / 대소문자 400 · 로그인 200 / 401 · 재발급 200 / 401 · 내 정보 401 / 200) | 성공 |
| E2 | 사용자별 권한 | 남의 기록 · 관리자 API 를 일반 회원이 못 씀 | 장치 켜기/끄기 · 회원 목록 일반 403 · 남의 번호 / 상세 / 원본 403 (B11) | 같은 테스트 모두 통과 · 기본 권한 `IsAuthenticated` (RF2) · 관리자 화면 아이디 읽기 전용 (RF22) | 성공 |
| E3 | 정상 AI 검사 (API · DB) | 실제 추론 · 업무 판정 · DB 저장 · 조회 API 가 같은 값 | v1.9 N5 실제 모델 (이물 3개 · 80.7%) | `e2e_live` **진짜 FastAPI**: 검사 200 → 시도 SUCCESS · 결과 · 원본 · 마트 저장 → 목록 · 상세 · 원본 파일 · 기간 분석 200 · 상세 판정 = DB 판정 (코드로 만든 그림이라 검출 0개) | 성공 |
| E3-1 | 정상 AI 검사 (화면 · 김치 이미지) | 화면 판정 · 신뢰도 · 검출 목록 = 기록 화면 상세 = DB | v1.9 N5 | 8-3 U3: 검사 67번 화면 · 로그 · DB · 기록 화면이 모두 NG · 5개 · 92.6% (0.9259) | 성공 |
| E4 | 이물 3개 검출 | 고정 응답 기준 결과 1건 · 상세 3건 | `test_ng_200_and_saved` (결과 1 · 박스 3 · 클래스 마트 2) | 같은 테스트 + **`test_three_boxes_detail_api_3`** (상세 API `box_count` 3 · `boxes` 3건 · NG) | 성공 |
| E5 | 정상 빈 검출 목록 | OK · 상세 0건 · 확신도 NULL | `test_ok_zero_boxes` | 같은 테스트 + `e2e_live` 진짜 모델 검출 0개 → OK · 박스 0 · 클래스 마트 0 · 확신도 NULL | 성공 |
| E6 | 같은 요청 다시 보내기 | 같은 요청 식별값이면 결과 중복 없음 (설계 기준) | - | 설계 (01 · 02 · 04) 에 요청 식별값이 없음. 지금 동작을 **`test_same_image_twice_two_attempts`** 로 기록: 같은 이미지 2번 → 검사 2건. 화면 두 번 누르기는 RF60 으로 막음 (8-3 U4) | 해당 없음 |
| E7 | FastAPI 장애 · 시간 초과 | 정상 판정으로 저장하지 않고 실패로 구분 | 실패 5가지 503 · FAILED (가짜 응답) | 가짜 응답 8가지 (시간 초과 · 연결 · 500 · 형식 · 키 없음 · 모르는 모델 · 확신도 범위 · label 길이) 503 · FAILED + **`e2e_live` 진짜 연결 실패** (아무도 듣지 않는 8009 포트): 503 · FAILED · 결과 없음 · 마트 판정 NULL. 실제 시간 초과는 가짜 응답으로만 확인 | 성공 |
| E8 | 잘못된 요청 | 04 의 오류 응답 (400 · 401 · 404 · 409) · 저장 안 함 | 400 (저장 안 함) · 401 · 409 · 404 | 같은 테스트 + jpg/png 외 400 (RF32) · 기간 범위 400 (RF37) · 회원 번호 400 (RF38) | 성공 |
| E9 | 검사 이력 조회 | 사용자 범위 · DB 결과 일치 | `test_dashboard.py` 19개 | `test_dashboard.py` 22개 + 개발 DB `check_data.py` (읽기만) 불일치 0: 시도 64 · 결과 56 · 박스 250 · 원본 64 · 검사 마트 64 · 클래스 마트 109 | 성공 |
| E10 | 관리자 통계 | 03 · 4_KPI 산식 · 건수 | 관리자 `all` 5건 · NG 66.67% · 클래스별 | 같은 테스트 통과 · 기간 분석 쿼리 4개 고정 ([4-1](4-1_코드리뷰리팩토링.md) 6-3) | 성공 |
| E11 | Django check · migration · test | 오류 · 빠진 migration 없음 · 테스트 결과 기록 | check 이상 없음 · 모두 `[X]` · "No changes detected" · 55개 | check 이상 없음 · `[X]` 33 · `[ ]` 0 · "No changes detected" · `local_tests` **79개 OK** · `e2e_live` 2개 OK | 성공 |
| E12 | 화면 (브라우저) | 리팩토링한 JS (RF1 · RF3 · RF35 · RF60 ~ RF64) 가 화면에서 그대로 동작 | v1.9 N4 | 8-3 U1 ~ U8 모두 성공 (2026-12-10 사용자 · U3 · U4 · U7 · U8 은 DB 로도 맞춤) | 성공 |

- 자동 테스트는 STEP 04 의 77개에서 79개가 되었습니다 (E4 · E6 의 두 개). `e2e_live` 는 `test_` 로 시작하지 않아 79개에 들어가지 않고, ai-server 를 켠 뒤 따로 돌립니다 (07 5장).
- 실행 명령 (`~/a_z/DRF`): `uv run python manage.py check` · `showmigrations` · `makemigrations --check --dry-run` · `test local_tests` · `test local_tests.e2e_live -v 2` · `shell < local_tests/check_data.py`

### 8-3. 사용자 확인 (브라우저 · 실제 모델) — 하나씩

서버 두 개를 평소처럼 켜고 순서대로 확인합니다. 캡처에서 비밀번호 · F12 요청 헤더 (토큰 · 쿠키) 는 잘라내고, 김치 이미지는 캡처에 넣지 않습니다. 하나 끝날 때마다 결과를 이 표에 적습니다.

| 번호 | 확인 | 기대 결과 | 결과 | 상태 |
| --- | --- | --- | --- | --- |
| U1 | 화면 열기 (F12 Network · Console) | `axios@1.22.0` 200 · Console 에 integrity 오류 없음 (RF64) | 2026-12-10 사용자 확인: `axios@1.22.0` 200 · Console 오류 없음 | 성공 |
| U2 | 회원가입 · 로그인 버튼을 빠르게 두 번 | 알림 1번만 · 로그인 뒤 사용자 칸 표시 (RF61) | 2026-12-10 사용자 확인: 가입 알림 1번 · 로그인 정상 | 성공 |
| U3 | 김치 이미지로 추론 → `/dash/` 상세 | 화면 판정 · 신뢰도 · 검출 목록이 나옴. Network 응답의 `attempt_id` 로 Django 로그 (`POST /insp/api/inference/ 200`) → FastAPI 로그 (`POST /predict 200`) → 기록 화면 상세 (같은 번호 · 같은 판정 · 같은 박스 수) 를 따라감 (E3-1) | 2026-12-10 검사 67번: 화면 이물 검출 · 92.6% · 5개 = Django · FastAPI 로그 200 (사용자) = DB 결과 NG · 0.9259 · box_count 5 · 박스 5줄 = 검사 마트 NG · 최고 0.9259 · 최저 0.8753 · 평균 0.9124 = 클래스 마트 branch 3 · plastic_stone_metal 2 = 기록 화면 상세 NG · 박스 5 · branch 3 · plastic_stone_metal 2 (사용자). DB 는 읽기만 해서 확인 | 성공 |
| U4 | 추론 중 다른 파일 고르기 | ② 가 꺼진 채 · 끝난 뒤 이전 결과가 새 이미지 아래에 나오지 않음 (RF60) | 2026-12-10 사용자 확인 (F12 Network Slow 3G 로 요청을 느리게 해서): 추론 중 버튼 회색 · A 결과가 B 아래에 안 나옴 · B 추론 정상. DB 검사 68 (17:38:59) · 69 (17:39:08) · 70 (17:39:27) 생김 (읽기만 확인). 처음 기록은 실행 전 예상이라 미검증으로 되돌렸다가 다시 실행함 | 성공 |
| U5 | 10MB 넘는 파일 | 요청 없이 "추론 실패: 이미지는 10MB 이하만 올릴 수 있습니다." (RF35) | 2026-12-10 사용자 확인: 코드로 만든 약 11MB png → 문장 나옴 · Network 에 inference 요청 없음 | 성공 |
| U6 | 기록 화면 [다음] 바로 [조회] · 일반 회원 / 관리자 | 목록이 조회 조건의 1페이지 (RF62) · 일반 회원은 본인 기록만 · 관리자는 회원 선택 칸 | 2026-12-10 사용자 확인: 관리자 회원 선택 칸 있음 · [다음] 바로 [조회] → 1페이지 · 일반 회원(U2 계정) 회원 선택 칸 없음 · 본인 기록만 | 성공 |
| U7 | 관리자로 장치 켜기 / 끄기 | 체크박스가 바뀌고 새로고침 뒤에도 유지 (RF1 이후 CSRF 없이 PATCH) | 2026-12-10 사용자 확인: camera-01 끄기 · 켜기 PATCH 200 · 새로고침 뒤 유지. DB 마지막 상태 camera-01 켜짐 (읽기만 · 바뀐 시각 칸은 없어 중간 상태는 DB 로 확인 못 함) | 성공 |
| U8 | AI 서버를 끄고 추론 | "추론 실패: AI 서버에 연결할 수 없습니다. …" · 기록 화면에 실패로 보임 (E7 화면) | 2026-12-10 사용자 확인: 실패 문장 나옴 · 기록 화면 실패. DB 검사 72번 FAILED · "AI 서버에 연결할 수 없습니다." · 결과 없음 · 원본 저장 · 검사 마트 FAILED · 판정 NULL (읽기만) | 성공 |

### 8-4. STEP 05 결과

| 항목 | 결과 |
| --- | --- |
| 성공 | E1 ~ E5 · E3-1 · E7 ~ E12 (자동 테스트 79개 · 진짜 FastAPI 2가지 · 개발 DB 점검 · 브라우저 U1 ~ U8) |
| 해당 없음 | E6 (설계에 요청 식별값 없음 · 지금 동작은 테스트로 기록) |
| 미검증 | 없음 (실제 시간 초과만 가짜 응답으로 확인 · E7) |
| 실패 | 없음 |
| 확인 중 생긴 개발 DB 기록 | 회원 1명 (U2) · 검사 66 ~ 72번 7건 (성공 6 · 실패 1). 지우지 않음 · 뒤에 `check_data.py` 다시 점검: 시도 71 · 결과 62 · 박스 280 · 불일치 0 |
| 기록 방식 | U4 는 처음에 실행 전 예상으로 적었다가 DB 에 기록이 없는 것을 보고 미검증으로 되돌린 뒤 다시 실행함. 사용자 확인 중 DB 에 흔적이 남는 것 (U2 · U3 · U4 · U7 · U8) 은 DB 를 읽어 맞춤 |
| 상태 | **STEP 05 끝** (2026-12-10) |

## 9. STEP 06 — PostgreSQL 로 바꿀 준비가 되었는가?

| 번호 | 확인 | 근거 | 상태 |
| --- | --- | --- | --- |
| 1 | ERD · 테이블명세서와 ORM · migration 이 일치 | [4-2](4-2_STEP03_파일별리뷰.md) 5-1 설계서 비교 · [4-1](4-1_코드리뷰리팩토링.md) 7-2 PK · FK 연결표 (모델 정보로 실행 확인) · `makemigrations --check` "No changes detected" | 완료 |
| 2 | 기존 API 요청 · 응답과 JWT · 권한 유지 | E1 · E2 · E8 · 4-2 5-3 (URL 15개 · 권한이 04 와 같음) | 완료 |
| 3 | 추론 · OK / NG · FAILED 처리가 설계대로 (UNKNOWN 은 설계에서 안 씀) | E3 · E4 · E5 · E7 | 완료 (화면 U3 · U8 성공) |
| 4 | 결과 · 검출 상세가 올바른 관계 · 건수로 저장 | E4 · E5 · `check_data.py` 불일치 0 | 완료 |
| 5 | SQLite 전용 코드 · 기존 데이터 호환성 위험 검토 | [4-3](4-3_STEP03_파일별리뷰2.md) 5-7 (raw SQL 없음 · 길이 · NULL · FK · JSON · 날짜 점검 0 · RF67 고침 · RF68 ~ RF73 전환 때) | 완료 |
| 6 | 수정한 파일과 이유를 설명할 수 있음 | 4-1 6-2 (필수 9개) · 7-1 · 4-2 · 4-3 리뷰 표 | 완료 |
| 7 | SQLite 에서 핵심 기능 수정 전후 검증 완료 | 8-2 (자동 · 진짜 FastAPI) · 8-3 U1 ~ U8 모두 성공 | 완료 |
| 8 | 지금 Git 버전과 SQLite DB 백업 | 새 백업 `~/a_z_backup/2026-12-10_after_refactor/` (커밋 `b9515c3` · 그 뒤는 문서 2개만 바뀌어 코드 · DB 같음 · DB · media · 모델 파일). STEP 01 백업은 리팩토링 전 것 | 완료 |
| 9 | 기존 데이터를 PostgreSQL 로 옮길지 결정 | 4-3 5-7 전환 방법 A (옮김) · B (새로 시작) | 완료: **A 옮김** (2026-12-11 사용자 결정 · 결과는 [06 · 5](5_PostgreSQL전환.md)) |

- 필수 항목이 남아 있으면 PostgreSQL 로 넘어가지 않습니다. **9개 모두 완료 (2026-12-11) → STEP 07 PostgreSQL 전환 ([06 · 5](5_PostgreSQL전환.md)).**
- `migrate` 는 새 DB 에 표를 만드는 명령이고 SQLite 데이터를 옮기지 않습니다. 옮기려면 4-3 5-7 의 A (`dumpdata` → 새 DB `migrate` → `loaddata` → PK · FK · 건수 · 자동 증가 번호 · 로그인 확인) 를 따릅니다. Django 기본 표 (contenttypes · 권한 · 관리자 기록 · 세션) 는 통째로 옮기지 않습니다.
- 전환 뒤에는 8-2 를 같은 명령으로 다시 돌리고, DBeaver 로 PostgreSQL 의 실제 표 · 제약 · 데이터를 확인합니다. Lakehouse · Data Mart 설계는 그대로 둡니다.
