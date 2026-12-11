# 06 · 5. PostgreSQL 전환 (STEP 07)

| 항목 | 내용 |
| --- | --- |
| 목적 | 운영 DB 를 SQLite 에서 PostgreSQL 로 바꾸고, 기존 데이터를 옮긴 뒤 같은 기능이 그대로 되는지 실제 실행으로 확인합니다 |
| 전제 | [4-4](4-4_STEP05_06_SQLite재검증.md) STEP 05 (SQLite 재검증 끝) · STEP 06 (전환 준비 9개) |
| 범위 | DB 서버 · 연결 설정 · 드라이버 · 기존 migration 적용 · 데이터 이전 · 검증. Docker 는 **PostgreSQL 컨테이너 하나**에만 쓰고 Django · FastAPI 는 지금처럼 WSL 에서 `uv run` 으로 실행 (Redis · Celery · 앱 전체 Docker 는 다음 단계) |
| 유지 | ERD · 업무 규칙 · API 계약 · JWT · 권한 · 화면 · AI 모델 · `models.py` · migration 33개 (초기화 · 삭제 없음) |
| 결과 표시 | 성공 / 실패 / 미검증 / 해당 없음 (07 7-1) · 검증 번호 `G` |

## 1. 결정 (2026-12-11 사용자)

| 결정 | 내용 | 이유 |
| --- | --- | --- |
| DB 서버 위치 | a_z 전용 Docker 컨테이너 (`docker run`) | 5432 는 다른 프로젝트 컨테이너가 씀 · sudo 없이 분리 · compose 는 앱 전체 Docker 단계에서 설계 |
| DB · 계정 이름 | DB `kimchi` · 계정 `kimchi_app` | 서비스 이름 기준 · 앱 계정은 최고 관리자가 아님 |
| `.env` 읽기 | `settings.py` 가 `DRF/.env` 를 직접 읽음 (새 라이브러리 없음) | `--env-file` 을 빠뜨리면 경고 없이 SQLite 로 실행되어 기록이 두 DB 로 나뉠 위험 |
| 데이터 | **A. 기존 데이터 옮김** (STEP 06 9번) | 회원 · 검사 이력 유지 · 이전 검증까지 남김 |
| 기록 위치 | 이 문서 (06 5장) | 리팩토링 기록(4장)과 나눔 |

## 2. 구성

| 항목 | 값 |
| --- | --- |
| 이미지 | `postgres:17-alpine` (서버 PostgreSQL 17.11 · Django 6.1 은 15 이상 필요) |
| 컨테이너 · 볼륨 | `kimchi-postgres` · `kimchi_pgdata` (`--restart unless-stopped`) |
| 포트 | `127.0.0.1:5433` → 컨테이너 5432 (이 PC 안에서만 접속) |
| DB | `kimchi` · 소유자 `kimchi_app` · `UTF8` · 정렬 `C` (요청 `C.UTF-8` · 바이트 순서 정렬 · RF69) |
| 앱 계정 | `kimchi_app`: 로그인 · `CREATEDB` (테스트 DB `test_kimchi` 용 · RF73) · 최고 관리자 아님 |
| 드라이버 | `psycopg[binary]>=3.3.10` (lock 3.3.10 · 추가만 하고 다른 패키지 버전 변화 없음 확인) |
| 접속 정보 | `DRF/.env` (Git 제외 · `git check-ignore` 확인): `DB_ENGINE` · `DB_NAME` · `DB_USER` · `DB_PASSWORD` · `DB_HOST` · `DB_PORT`. 예시는 `DRF/.env.example` (값 없음 · Git 포함) |
| 컨테이너 관리자 비밀번호 | `~/a_z_secrets/kimchi_pg_admin.env` (`POSTGRES_PASSWORD` · 저장소 밖) · Django 는 쓰지 않음 |
| 비밀번호 | 둘 다 `openssl rand -hex 16` 으로 만들어 파일에만 씀 (화면 · 문서 · 명령에 나오지 않음) |

**바뀐 코드**

| 파일 | 바뀐 곳 | 이유 |
| --- | --- | --- |
| `DRF/config/settings.py` | `import os` · `BASE_DIR` 아래 `DRF/.env` 의 `KEY=VALUE` 를 환경변수로 읽기 (이미 있는 환경변수가 우선) · `DATABASES`: `DB_ENGINE=postgresql` 이면 PostgreSQL (값은 모두 환경변수) · 아니면 SQLite 그대로 | 비밀번호를 코드에 쓰지 않음 · SQLite 로 되돌릴 수 있게 |
| `DRF/pyproject.toml` · `DRF/uv.lock` | `psycopg[binary]` 추가 | PostgreSQL 드라이버 (RF72) |
| `DRF/.env.example` | 새 파일 | 변수 이름 안내 |
| 그대로 | `models.py` · migration · `views.py` · `serializers.py` · `services.py` · `urls.py` · 화면 · `ai-server/` | ORM 만 쓰고 raw SQL 이 없음 ([4-3](4-3_STEP03_파일별리뷰2.md) 5-7) |

**SQLite 로 되돌리기**: 한 번만 `DB_ENGINE=sqlite uv run python manage.py …`, 계속이면 `DRF/.env` 의 `DB_ENGINE` 줄을 지우거나 `sqlite` 로. `db.sqlite3` 는 지우지 않고 둡니다. 단, 전환 뒤 PostgreSQL 에 쌓인 기록은 SQLite 에 없으므로 되돌리기 전에 그 기록을 어떻게 할지 먼저 정합니다.

## 3. 진행 순서와 실행 결과 (2026-12-11)

| 번호 | 한 일 | 실행 결과 | 상태 |
| --- | --- | --- | --- |
| G1 | 백업 · 이전 전 SQLite 고정 | `~/a_z_backup/2026-12-10_after_refactor/` (커밋 `b9515c3` · 이후 문서만 바뀜) · `~/a_z_backup/2026-12-11_pg/` (`db.sqlite3` 복사 · 내보내기 · 스냅숏 · 권한 600). 서버를 끄고 내보냄 · 가져오기 전 `cmp` 로 SQLite 가 바뀌지 않은 것 확인 | 성공 |
| G2 | 컨테이너 · 계정 · DB | `pg_isready` accepting · `kimchi_app` 최고 관리자 f · CREATEDB t · 로그인 t · `kimchi` 소유자 `kimchi_app` · UTF8 | 성공 |
| G3 | Django 연결 | `connection.vendor` postgresql · NAME `kimchi` · USER `kimchi_app` · 127.0.0.1:5433 · 서버에 물어본 `current_database()` · `current_user` 도 같음 · `check` 이상 없음 · 표 0개 | 성공 |
| G4 | migration | 빈 DB 에 기존 33개 `migrate` → `showmigrations` `[X]` 33 · `[ ]` 0. migration 이 넣는 장치 (1 web-upload · 2 camera-01) · 모델 (1) 번호가 SQLite 와 같음 | 성공 |
| G5 | 데이터 이전 (A) | `dumpdata --format xml --natural-foreign` (contenttypes · 권한 · 관리자 기록 · 세션 제외 · 모든 줄에 원래 PK) → `loaddata` 684줄 | 성공 |
| G6 | 건수 · 저장값 · PK · FK 비교 | `local_tests/db_snapshot.py` 로 두 DB 의 모든 표 · 모든 줄 · 모든 칸을 PK 순서로 떠서 비교: 회원 7 · 장치 2 · 모델 1 · 시도 71 · 결과 62 · 박스 280 · 원본 71 · 검사 마트 71 · 클래스 마트 119 · 그룹 0 → **다른 칸 0 (전체 완전히 같음)** · 비밀번호 해시 · FK 번호 포함 | 성공 |
| G7 | 자동 증가 번호 | 9개 표 모두 다음 번호 = 가장 큰 번호 + 1 (검사 73 · 결과 65 · 박스 284 …) | 성공 |
| G8 | 제약 · 데이터 점검 | FK 제약 8개 (ERD 관계 8개와 같음) · `check_data.py` 를 PostgreSQL 에 실행 → 불일치 0 · 원본 파일 없음 0 · 해시 다름 0 (`media/` 상대 경로 그대로 연결) | 성공 |
| G9 | 로컬 자동 테스트 | `test local_tests` → PostgreSQL 테스트 DB `test_kimchi` 를 만들고 79개 OK (RF69 회원 목록 정렬 · RF70 한국시간 기간 · 일별 집계 포함) | 성공 |
| G10 | 진짜 FastAPI 와 끝까지 | `test local_tests.e2e_live` 2개 OK (테스트 DB): 검사 200 → 저장 → 목록 · 상세 · 원본 · 기간 분석 200 / 연결 실패 503 · FAILED · 결과 없음 | 성공 |

**바로잡은 것 — 첫 가져오기의 날짜 잘림**: 처음에는 `dumpdata` 기본 형식(JSON)으로 옮겼는데, G6 비교에서 날짜 칸 275개가 다르게 나왔습니다. 마이크로초가 밀리초로 잘려 있었고 (`05:53:37.366618` → `05:53:37.366000`), 그 밖의 차이는 0 이었습니다. 원인은 PostgreSQL 이 아니라 Django JSON 직렬화 (`django/core/serializers/json.py` 94 ~ 95줄 `r = r[:23] + r[26:]` · 밀리초까지만 씀) 입니다. 또 `--natural-primary` 를 쓰면 회원 줄이 PK 없이 나가는 것도 확인했습니다. 사용자 승인 뒤 PostgreSQL 쪽 데이터만 `flush` 로 비우고 (표 · migration · SQLite 는 그대로) **XML 형식 · PK 포함**으로 다시 가져와 G6 이 다른 칸 0 이 되었습니다. → 07 10장 규칙.

## 4. 사용자 확인 (브라우저 · DBeaver) — 하나씩

| 번호 | 확인 | 기대 결과 | 결과 | 상태 |
| --- | --- | --- | --- | --- |
| G11 | Django · AI 서버를 다시 켬 | 다시 켠 Django 가 PostgreSQL 을 씀 (전환 전에 켠 서버는 SQLite 를 씀) | 2026-12-11 사용자가 다시 켬: Django · AI 서버 08:41 시작 (`DRF/.env` 를 만든 뒤 · 그 전 서버는 08:21 시작이라 SQLite 를 쓰고 있었음). SQLite 는 내보낸 복사본과 `cmp` 로 같음 → 두 DB 가 어긋나지 않음. PostgreSQL 에 실제로 쓰는지는 G14 로 확인 | 성공 |
| G12 | 기존 계정 로그인 (관리자 · 일반) | 옮긴 비밀번호 해시로 로그인 · 권한 그대로 (관리자: 회원 선택 칸 · 장치 체크박스 / 일반: 없음). JWT 로그인은 `last_login` 을 바꾸지 않음 (`UPDATE_LAST_LOGIN` 기본값 False) → DB 쪽 증거는 G14 | 2026-12-11 사용자 확인: 관리자 (admin) 로그인 · 회원 선택 칸 있음 / 일반 회원 로그인 · 회원 선택 칸 없음 | 성공 |
| G13 | 기록 화면 기존 기록 | 옮긴 기록 · 원본 이미지 · 기간 분석이 전환 전과 같음 | 2026-12-11 사용자 확인 (admin): 맨 위 72번 (실패 · 12-10 17:43) · 회원 선택 기본 (본인) 42건 · 전체 71건 · user001 5건 · 원본 이미지 열림 · 기간 분석 나옴. API 를 PostgreSQL 에 직접 불러 같은 건수 확인 (본인 42 · `user=all` 71 · user001 5 · 전체 + 12-04 ~ 12-10 71). 기간 분석 숫자를 전환 전과 하나씩 비교하지는 않음 (데이터는 G6 스냅숏 비교로 같음) | 성공 |
| G14 | AI 검사 (김치 이미지) | 새 검사 번호 73 · 화면 = API = DB (결과 · 박스 · 마트) | 2026-12-11 사용자 확인 (admin): 화면 73번 · 이물 · 박스 6개. PostgreSQL 읽기: 시도 73 (SUCCESS · 장치 1 · 모델 1 · 10:16 KST) · 결과 65 (NG · 0.9209 · box_count 6 · 314.4ms) · 박스 6줄 · lakehouse_raw 76 · inspection_mart 73 · class_mart 2줄 (최대 121) → G7 의 다음 번호대로 이어짐 · 검사 수 71 → 72. SQLite 는 `cmp` 로 그대로 → 새 기록은 PostgreSQL 에만 | 성공 |
| G15 | 서버 재시작 뒤 유지 | Django 를 다시 켜도 G14 기록이 그대로 | 2026-12-11 사용자 확인: Django 를 10:16:58 에 다시 켬 (73번 검사 10:16:06 뒤 · 프로세스 시작 시각으로 확인) → 기록 화면 맨 위 73번 그대로 · 전체 72건. 컨테이너 (`kimchi-postgres`) 재시작 뒤 유지는 미확인 | 성공 |
| G16 | DBeaver 구조 비교 | 표 · 칸 · 자료형 · PK · FK · 제약 · 인덱스가 02 ERD · 03 테이블명세서와 같음 | 2026-12-11 사용자: DBeaver 접속 성공 · 표 · 연결선 보임 (ER 그림에 `insp_detection_box` 가 빠져 보임 → 표는 있음, 박스 6줄 읽음). Claude: `information_schema` · `pg_constraint` · `pg_indexes` 를 읽어 03 · 3 / 5 / 6 과 비교 → a_z 표 9개 · 칸 73개 자료형 · 길이 · NULL 모두 같음 · PK 9 · FK 8 · UNIQUE · CHECK 모두 03 · 3 7장과 같음 · 03 · 3 8장 인덱스 모두 있음. 문서에 없는 점 3가지는 아래 "G16 에서 찾은 것" | 성공 |

**G16 에서 찾은 것 (문서에 없는 점 · 잘못은 아님)**

| 번호 | 실제 PostgreSQL | 03 문서 | 이유 |
| --- | --- | --- | --- |
| 1 | FK 8개가 모두 `DEFERRABLE INITIALLY DEFERRED` 이고 `ON DELETE` 가 없음 (DBeaver 에는 NO ACTION 으로 보임) | 03 · 3 7장 삭제 규칙 (PROTECT · CASCADE) | Django 는 `on_delete` 를 DB 가 아니라 Python 에서 처리함 → 삭제 규칙은 Django 를 거칠 때만 지켜짐 (DB 에서 직접 지우면 FK 오류) |
| 2 | 인덱스 29개 · 03 · 3 8장에 없는 것: UNIQUE · PK 가 만드는 인덱스, `dash_class_mart.attempt_id` FK 인덱스, `*_like` (`varchar_pattern_ops`) 4개 (username · code · model_key · file_sha256) | 03 · 3 8장 (목적이 있는 인덱스만) | `*_like` 는 PostgreSQL 에서만 Django 가 자동으로 만듦 (`LIKE 'abc%'` 검색용) · SQLite 에는 없음 |
| 3 | 제약 · 인덱스 이름이 옛 이름 (`accounts_user_pkey` · `inspections_*` · `dashboard_*`) | 03 은 "(자동)" | 표 이름을 `acc_` · `insp_` · `dash_` 로 바꾼 migration 이 표 이름만 바꾸고 제약 · 인덱스 이름은 그대로 둠 · 동작에는 영향 없음 |

- 1 · 2 번은 사용자 결정으로 03 · 3 (7장 삭제 규칙 아래 · 8장 인덱스 아래) 에 설명을 넣음. 3 번은 이 기록으로 둠.

## 5. 문서 표기 갱신 (2026-12-11)

| 문서 | 바꾼 곳 |
| --- | --- |
| `README.md` | 3장 DB 줄 → PostgreSQL 17 · 7장 준비물 (Docker) · 실행 순서에 "2) DB 컨테이너" · `.env.example` 복사 · 실행 확인에 `docker ps` · 07 10장 안내 |
| `docs/01_기능정의서.md` | 1-1 DB 줄 → PostgreSQL 17 (전환 날짜 · 06 · 5 링크) |
| `docs/02_ERD.md` | 8장 다음 변경 후보에서 "DB 전환" 줄을 빼고 끝났다는 문장으로 |
| `docs/03_테이블명세서/3_운영DB테이블.md` | 머리 표 DB 줄 · 7장 삭제 규칙은 Django 가 처리 (G16 1) · 8장 실제 인덱스 29개 (G16 2) |
| `docs/06_실행검증및연결도/3_코드구조.md` | DRF 트리에 `.env.example` · `settings.py` 줄에 `DATABASES` 분기 |
| `docs/07_공통개발규약.md` | 마이그레이션 전 백업 문장 → `~/a_z_backup/<날짜>/` · 전환 뒤는 10장 |
| `docs/README.md` | v1.10 줄 "PostgreSQL 전환 전 · SQLite 그대로" → "SQLite 에서 진행" |
| 그대로 | 06 · 2-1 / 2-2 · README 아키텍처 그림 (`make_pipeline.py`) 은 "저장소" · "DB" 로만 적혀 있어 SQLite 표기가 없음 · 06 · 4-x · 07 5장 리뷰 블록은 그때의 기록이라 그대로 |

**`DRF/requirements.txt` 다시 만듦 (2026-12-11 · 사용자 결정)**: 첫 무렵 커밋 (`a593aa4`) 뒤로 바뀌지 않아 `djangorestframework-simplejwt` · `psycopg` 가 빠져 있었음 (`pip install -r` 로는 JWT · PostgreSQL 동작 안 함). `uv export --format requirements-txt --no-hashes --no-dev` 로 다시 만듦 → 기존 10개 버전 그대로 · simplejwt 5.5.1 · pyjwt 2.15.1 · psycopg 3.3.10 · psycopg-binary 3.3.10 · typing-extensions 4.16.0 · tzdata (Windows 만) 추가. 확인: 빈 가상환경 (Python 3.12) 에 이 파일만으로 설치 → import 성공 (psycopg `binary`) · `check` 이상 없음 · PostgreSQL `kimchi` 연결 · 로컬 테스트 79개 OK → 07 8장 버전 기록 규칙에 DRF 추가.
