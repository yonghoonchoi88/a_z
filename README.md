# Vision AI 김치 이물 검사 웹 시스템

김치 사진을 올리면 AI(YOLO11)가 이물(나뭇잎 · 플라스틱 · 벌레 등)을 찾아 **정상(OK) / 불량(NG)** 을 판정하고, 검사 기록을 저장해 사용자는 내 검사 이미지와 기간 분석을, 관리자는 회원별 · 전체 현황을 확인하는 웹 서비스입니다.

| 항목 | 내용 |
| --- | --- |
| 저장소 | `yonghoonchoi88/a_z` |
| 버전 | v1.9 (2026-12-09) — 변경 이력은 [docs 안내 3장](docs/README.md) · Git 커밋 |

---

## 1. 프로젝트 소개 및 개발 목적

| 구분 | 내용 |
| --- | --- |
| 문제 | 김치 공장의 이물 검사를 사람 눈으로 하면 놓치거나 기록이 남지 않음 |
| 해결 | 앞서 학습한 김치 이물 검출 모델(YOLO11, `AI/`)을 웹 서비스로 연결해 **검사 · 기록 · 분석**을 한 곳에서 |
| 목적 | 기능 정의 → ERD · 테이블 → API → 화면 → 실행 검증까지 설계 문서와 코드를 함께 만들고, 실제 실행 결과로 확인 |

- 김치 이미지와 모델 파일(`*.pt`)은 NDA 라서 Git 에 올리지 않습니다. 문서의 화면 사진은 김치가 아닌 이미지로 찍었습니다.

## 2. 주요 기능

| 기능 ID | 구분 | 기능 |
| --- | --- | --- |
| F-01 ~ F-03 · F-17 | 회원 | 회원가입 · JWT 로그인 · 로그인 상태 유지(자동 재발급) · 로그아웃 |
| F-04 · F-05 · F-18 · F-19 | 검사 | 이미지 불러오기 → AI 추론 → 정상 / 이물 검출, 검사 장치 선택 · 켜기/끄기(관리자) |
| F-06 ~ F-08 · F-20 | 기록 | 검사 1회마다 시도 · 원본 · 결과 · 박스 · 마트를 한 트랜잭션으로 저장 (장치 꺼짐 · AI 서버 장애도 실패로 기록) |
| F-09 · F-10 · F-22 | 조회 | 내 이미지 목록(15건씩) · 1장 상세(원본 위 박스) · 원본 보호 |
| F-11 · F-12 | 관리 | Django 관리자 화면: 회원 권한 · 장치 · 모델 관리, 기록은 보기 전용 |
| F-13 ~ F-15 · F-21 | 분석 | 기간 분석: 검사 현황 · 불량률 · 실패율 · 확신도 · 일별 · 클래스별, 관리자는 회원 1명 / 전체 |

- 전체 기능과 화면 · API 대응은 [01 기능정의서](docs/01_기능정의서.md) 3장에 있습니다.

## 3. 사용 기술 및 개발 환경

| 구분 | 기술 |
| --- | --- |
| 웹 서버 · API | Python 3.12 · Django 6.1 · Django REST framework 3.18 · Simple JWT 5.5 |
| AI 서버 | Python 3.10 · FastAPI · Uvicorn · Ultralytics 8.4.175 YOLO11 (`final_best.pt`, imgsz 1280, conf 0.25) · PyTorch 2.14.1 (CUDA 13.0) |
| 화면 | Django 템플릿 · HTML · CSS · JavaScript (axios) |
| DB | PostgreSQL 17 (Docker 컨테이너 `kimchi-postgres` 하나 · 드라이버 psycopg 3) · 전환 전 SQLite 는 되돌리기 · 비교용으로 남김 |
| 개발 환경 | Windows + WSL2 (Ubuntu) · uv · VS Code · Git / GitHub |
| 설계 도구 | Figma (화면) · Lucidchart (ERD) · SVG 흐름 그림 (`docs/images/pipeline/make_pipeline.py`) · Mermaid (분기 · 순서 그림) |

## 4. 시스템 아키텍처

![시스템 아키텍처 — 브라우저 · Django DRF 웹 서버 · FastAPI AI 서버 · 저장소](docs/images/pipeline/overview_architecture.svg)

- **화면(SCR-001 · SCR-002)과 API 는 모두 JWT** 입니다. 일반 회원과 관리자가 같은 방식으로 로그인해 토큰을 받고, 회원 목록 · 장치 켜기/끄기 같은 관리자 전용 API 는 같은 토큰에서 `is_staff` 를 확인합니다. (일반 회원 403)
- **`/admin/`(SCR-003)만 Django 관리자 사이트 기본 방식인 세션 로그인**을 씁니다. 이 세션으로는 API 를 부를 수 없습니다. (401, [06 · 1-2_인증화면AI검증 12장](docs/06_실행검증및연결도/1-2_인증화면AI검증.md) J5)
- AI 추론은 DRF 가 직접 하지 않고, `ai_gateway` 가 **FastAPI AI 서버**(:8001)의 `POST /predict` 를 불러 검출 결과(클래스 · 확신도 · 위치)를 받습니다. **OK / NG 판정과 저장은 DRF 가 합니다.** AI 서버가 꺼져 있으면 검사는 실패로 기록됩니다.
- 검사 한 번이 저장되고 조회되기까지의 흐름은 [06 · 2-2_데이터파이프라인](docs/06_실행검증및연결도/2-2_데이터파이프라인.md), 테이블 관계는 [02 ERD](docs/02_ERD.md) 에 있습니다.

## 5. 프로젝트 디렉토리 구조

```
a_z/
├── README.md        이 파일
├── docs/            설계 · 검증 문서 (01 ~ 07, 안내는 docs/README.md)
│   └── daily_csv/   날짜별 작업 기록 (MM_DD.csv)
├── DRF/             웹 서버 · API (Django + DRF)
│   ├── config/      설정 · 주소
│   ├── accounts/    회원 · JWT · 관리자 화면 권한
│   ├── inspections/ 메인 화면 · AI 검사 · 장치
│   ├── ai_gateway/  FastAPI 호출 통로
│   ├── dashboard/   원본 · 마트 · 조회 · 기간 분석
│   ├── templates/   base.html · inspections/main.html · dashboard/dashboard.html
│   └── static/      css/ · js/
├── ai-server/       AI 서버 (FastAPI · main.py, 모델 파일은 models/ 에)
└── AI/              모델 학습 (학습 코드 · 성능 평가 · 학습 완료 모델)
```

- 파일마다의 역할 · 주요 클래스 · 함수는 [06 · 3_코드구조](docs/06_실행검증및연결도/3_코드구조.md) 에 폴더 순서대로 있습니다.

## 6. 실제 구현 화면

| SCR-001 메인 화면 `/` | SCR-002 검사 기록 · 분석 `/dash/` | SCR-003 관리자 화면 `/admin/` |
| --- | --- | --- |
| ![메인 화면](docs/images/screen_main_real.png) | ![검사 기록 · 분석 화면](docs/images/screen_dashboard_real.png) | ![관리자 화면](docs/images/screen_admin_real.png) |
| 회원가입 · 로그인 · 이미지 불러오기 · AI 추론 · 검사 장치 · 결과 | 기간 · 회원 선택(관리자) · 이미지 목록(15건씩) · 원본 위 박스 · 상세 지표 · 기간 분석 | 회원 권한 · 장치 · AI 모델 관리, 검사 기록은 보기 전용 |

- 화면 설계(Figma)와 요소 · 기능 · 동작 · 상태는 [05 화면설계서](docs/05_화면설계서/README.md) 에 있습니다.

## 7. 프로젝트 실행 방법

| 서버 | Python | 패키지 관리 | 준비물 |
| --- | --- | --- | --- |
| 웹 서버 `DRF/` | 3.12 | [uv](https://docs.astral.sh/uv/) (`requirements.txt` 도 있음) | Docker (PostgreSQL 컨테이너 하나 · 없으면 SQLite 로 실행 가능) |
| AI 서버 `ai-server/` | 3.10 (학습 환경과 같음) | uv (`requirements.txt` 도 있음) | 모델 파일 `ai-server/models/final_best.pt` (NDA, Git 에 없음 → 따로 받아서 넣기) · NVIDIA GPU (없으면 CPU 로 동작, 느림) |

```bash
# 1) AI 서버 (터미널 1, a_z 최상위에서)
cd ai-server
uv sync
uv run uvicorn main:app --host 127.0.0.1 --port 8001
```

```bash
# 2) DB (PostgreSQL 17 컨테이너 하나 · 처음 한 번만, Docker 필요)
#    관리자 비밀번호는 저장소 밖 파일에만 둠: ~/a_z_secrets/kimchi_pg_admin.env 에 POSTGRES_PASSWORD=<임의 값>
docker run -d --name kimchi-postgres --restart unless-stopped \
  --env-file ~/a_z_secrets/kimchi_pg_admin.env \
  -e POSTGRES_INITDB_ARGS="--encoding=UTF8 --locale=C.UTF-8" \
  -p 127.0.0.1:5433:5432 -v kimchi_pgdata:/var/lib/postgresql/data postgres:17-alpine
#    컨테이너 안에서 앱 계정 kimchi_app (LOGIN · CREATEDB) 과 DB kimchi (소유자 kimchi_app · UTF8) 를 만듦
#    → 자세한 순서 · 이유는 docs/06_실행검증및연결도/5_PostgreSQL전환.md 2 · 3장
```

```bash
# 3) 웹 서버 (터미널 2, a_z 최상위에서)
cd DRF
uv sync

# DB 접속 정보: 예시를 복사한 뒤 DB_PASSWORD 에 kimchi_app 비밀번호를 넣음 (.env 는 Git 제외)
# .env 가 없거나 DB_ENGINE 이 postgresql 이 아니면 SQLite (db.sqlite3) 를 씀
cp .env.example .env

# 테이블 생성 + 기본 장치(web-upload · camera-01) · AI 모델 등록
uv run python manage.py migrate

# 관리자 계정
uv run python manage.py createsuperuser

# http://127.0.0.1:8000/
uv run python manage.py runserver
```

| 주소 | 화면 |
| --- | --- |
| `http://127.0.0.1:8000/` | SCR-001 메인 화면 (회원가입 · 로그인 · 검사) |
| `http://127.0.0.1:8000/dash/` | SCR-002 검사 기록 · 분석 |
| `http://127.0.0.1:8000/admin/` | SCR-003 관리자 화면 |
| `http://127.0.0.1:8001/health` | AI 서버 · 모델 준비 상태 (모델이 없으면 503) |
| `http://127.0.0.1:8001/docs` | AI 서버 Swagger |

- AI 서버가 꺼져 있어도 웹 서버는 동작하고, 검사는 실패로 기록됩니다.
- DB 규칙 (접속 정보 위치 · 지우는 작업 · 백업 · 데이터 이전 · SQLite 로 되돌리기) 은 [07 공통개발규약 10장](docs/07_공통개발규약.md) 에 있습니다. `.env` 를 바꾸면 `runserver` 를 다시 켭니다.

**실행 확인**

```bash
cd ~/a_z/DRF
docker ps --filter name=kimchi-postgres  # DB 컨테이너가 Up
uv run python manage.py check            # 설정 · 모델 점검 (no issues 가 나와야 함)
uv run python manage.py showmigrations   # 모든 migration 이 [X]
curl http://127.0.0.1:8001/health         # AI 서버 · 모델 준비 (200)
```

- 화면에서: 회원가입 → 로그인 → 메인 화면에서 이미지 선택 → **추론** → 판정 표시 → `/dash/` 기록 목록 · 상세에 같은 판정이 보이면 정상입니다.
- 코드 리뷰 · 리팩토링 뒤 확인 결과 (자동 테스트 · AI 서버와 이어 본 확인 · 측정값) 는 [06 · 4-1_코드리뷰리팩토링](docs/06_실행검증및연결도/4-1_코드리뷰리팩토링.md) 6 · 7장에 있습니다.
- 모델 경로는 환경변수 `MODEL_PATH` 로 바꿀 수 있습니다. (`ai-server/main.py`)
- uv 없이 설치할 때: `pip install -r ai-server/requirements.txt`. 파일 3번째 줄의 `--extra-index-url` 이 CUDA 용 PyTorch 주소입니다. `uv export` 로 파일을 다시 만들면 이 줄을 다시 넣어야 합니다.

## 8. 설계 문서 링크

| 번호 | 문서 | 답하는 질문 |
| --- | --- | --- |
| 01 | [기능정의서](docs/01_기능정의서.md) | 무엇을 개발하는가? |
| 02 | [ERD](docs/02_ERD.md) | 데이터를 어떻게 연결하는가? |
| 03 | [테이블명세서](docs/03_테이블명세서/README.md) | 데이터를 어떻게 저장하고 계산하는가? |
| 04 | [API명세서](docs/04_API명세서/README.md) | 어떤 데이터를 주고받는가? |
| 05 | [화면설계서](docs/05_화면설계서/README.md) | 화면에서 어떻게 동작하는가? |
| 06 | [실행검증및연결도](docs/06_실행검증및연결도/README.md) | 실제 코드가 어떻게 실행되는가? |
| 07 | [공통개발규약](docs/07_공통개발규약.md) | 어떤 규칙으로 개발하는가? |

- 문서 지도 · 읽는 순서 · 버전 요약은 [docs/README.md](docs/README.md) 에 있습니다.
