# Vision AI 김치 이물 검사 웹 시스템

김치 사진을 올리면 AI(YOLO11)가 이물(나뭇잎 · 플라스틱 · 벌레 등)을 찾아 **정상(OK) / 불량(NG)** 을 판정하고, 검사 기록을 저장해 사용자는 내 검사 이미지와 기간 분석을, 관리자는 회원별 · 전체 현황을 확인하는 웹 서비스입니다.

| 항목 | 내용 |
| --- | --- |
| 저장소 | `yonghoonchoi88/a_z` (prj07 확장 프로젝트) |
| 버전 | v1.7 (2026-12-07) — 변경 이력은 [docs 안내 4장](docs/README.md) · Git 커밋 |
| 과정 | Vision AI 교육 과정 3 ~ 6회차 산출물 (교수님 산출물 정리표 6회차 최종 기준) |

---

## 1. 프로젝트 소개 및 개발 목적

| 구분 | 내용 |
| --- | --- |
| 문제 | 김치 공장의 이물 검사를 사람 눈으로 하면 놓치거나 기록이 남지 않음 |
| 해결 | 이전 교과에서 만든 김치 이물 검출 모델(YOLO11, `kimchi/`)을 웹 서비스로 연결해 **검사 · 기록 · 분석**을 한 곳에서 |
| 목적 | 기능 정의 → ERD · 테이블 → API → 화면 → 실행 검증까지 설계 문서와 코드를 함께 만들고, 실제 실행 결과로 확인 |

- 김치 이미지와 모델 파일(`*.pt`)은 NDA 라서 Git 에 올리지 않습니다. 문서의 화면 사진은 김치가 아닌 이미지로 찍었습니다.

## 2. 주요 기능

| 구분 | 기능 | 기능 ID |
| --- | --- | --- |
| 회원 | 회원가입 · JWT 로그인 · 로그인 상태 유지(자동 재발급) · 로그아웃 | F-01 ~ F-03 · F-17 |
| 검사 | 이미지 불러오기 → AI 추론 → 정상 / 이물 검출, 검사 장치 선택 · 켜기/끄기(관리자) | F-04 · F-05 · F-18 · F-19 |
| 기록 | 검사 1회마다 시도 · 원본 · 결과 · 박스 · 마트를 한 트랜잭션으로 저장 (장치 꺼짐 · AI 서버 장애도 실패로 기록) | F-06 ~ F-08 · F-20 |
| 조회 | 내 이미지 목록(15건씩) · 1장 상세(원본 위 박스) · 원본 보호 | F-09 · F-10 · F-22 |
| 분석 | 기간 분석: 검사 현황 · 불량률 · 실패율 · 확신도 · 일별 · 클래스별, 관리자는 회원 1명 / 전체 | F-13 ~ F-15 · F-21 |
| 관리 | Django 관리자 화면: 회원 권한 · 장치 · 모델 관리, 기록은 보기 전용 | F-11 · F-12 |

- 전체 기능과 화면 · API 대응은 [01 기능정의서](docs/01_기능정의서.md) 3장에 있습니다.

## 3. 사용 기술 및 개발 환경

| 구분 | 기술 |
| --- | --- |
| 웹 서버 · API | Python 3.12 · Django 6.1 · Django REST framework 3.18 · Simple JWT 5.5 |
| AI 서버 | FastAPI · Uvicorn · Ultralytics YOLO11 (`final_best.pt`, imgsz 1280, conf 0.25) · PyTorch (CPU) |
| 화면 | Django 템플릿 · HTML · CSS · JavaScript (axios) |
| DB | SQLite (개발) → PostgreSQL (운영 예정) |
| 개발 환경 | Windows + WSL2 (Ubuntu) · uv · VS Code · Git / GitHub |
| 설계 도구 | Figma (화면) · Lucidchart (ERD) · Mermaid (문서 안 그림) |

## 4. 시스템 아키텍처

```mermaid
flowchart LR
    U["브라우저<br/>SCR-001 메인 · SCR-002 기록 · 분석"] -- "JSON + Bearer (JWT)" --> D
    A["관리자<br/>/admin/ (세션)"] --> D
    subgraph D["DRF 웹 서버 :8000"]
        AC["accounts<br/>회원 · JWT · 관리자 권한"]
        IN["inspections<br/>검사 · 장치"]
        GW["ai_gateway<br/>AI 호출 통로"]
        DB2["dashboard<br/>원본 · 마트 · 조회"]
    end
    IN --> GW -- "POST /predict" --> F["FastAPI AI 서버 :8001<br/>YOLO11"]
    D --> S[("DB<br/>운영 · 원본(Bronze) · 마트")]
    D --> M["media/raw/<br/>원본 이미지 (Git 제외)"]
```

- 검사 한 번이 저장되고 조회되기까지의 흐름은 [06 · 2_기능구현파이프라인](docs/06_실행검증및연결도/2_기능구현파이프라인.md), 테이블 관계는 [02 ERD](docs/02_ERD.md) 에 있습니다.

## 5. 프로젝트 디렉토리 구조

```
a_z/
├── README.md        이 파일
├── docs/            설계 · 검증 문서 (01 ~ 07, 안내는 docs/README.md)
├── DRF/             웹 서버 · API (Django + DRF)
│   ├── config/      설정 · 주소
│   ├── accounts/    회원 · JWT · 관리자 화면 권한
│   ├── inspections/ 메인 화면 · AI 검사 · 장치
│   ├── ai_gateway/  FastAPI 호출 통로
│   ├── dashboard/   원본 · 마트 · 조회 · 기간 분석
│   ├── templates/   base.html · inspections/main.html · dashboard/dashboard.html
│   └── static/      css/ · js/
├── AI/              AI 서버 (FastAPI)
└── kimchi/          이전 교과 결과 (학습 코드 · 성능 평가 · 학습 완료 모델)
```

- 파일마다의 역할 · 주요 클래스 · 함수는 [06 · 3_코드구조](docs/06_실행검증및연결도/3_코드구조.md) 에 폴더 순서대로 있습니다.

## 6. 실제 구현 화면

| SCR-001 메인 화면 `/` | SCR-002 검사 기록 · 분석 `/dashboard/` | SCR-003 관리자 화면 `/admin/` |
| --- | --- | --- |
| ![메인 화면](docs/images/screen_main_real.png) | ![검사 기록 · 분석 화면](docs/images/screen_dashboard_real.png) | ![관리자 화면](docs/images/screen_admin_real.png) |
| 회원가입 · 로그인 · 이미지 불러오기 · AI 추론 · 검사 장치 · 결과 | 기간 · 회원 선택(관리자) · 이미지 목록(15건씩) · 원본 위 박스 · 상세 지표 · 기간 분석 | 회원 권한 · 장치 · AI 모델 관리, 검사 기록은 보기 전용 |

- 화면 설계(Figma)와 요소 · 기능 · 동작 · 상태는 [05 화면설계서](docs/05_화면설계서/README.md) 에 있습니다.

## 7. 프로젝트 실행 방법

준비: Python 3.12 · [uv](https://docs.astral.sh/uv/) · 모델 파일 `kimchi/detection-model/models/final/final_best.pt` (NDA, Git 에 없음 → 따로 받아서 넣기)

```bash
# 1) AI 서버 (터미널 1)
cd AI
uv sync
uv run uvicorn app.main:app --host 127.0.0.1 --port 8001

# 2) 웹 서버 (터미널 2)
cd DRF
uv sync
uv run python manage.py migrate            # 테이블 생성 + 기본 장치(web-upload · camera-01) · AI 모델 등록
uv run python manage.py createsuperuser    # 관리자 계정
uv run python manage.py runserver          # http://127.0.0.1:8000/
```

| 주소 | 화면 |
| --- | --- |
| `http://127.0.0.1:8000/` | SCR-001 메인 화면 (회원가입 · 로그인 · 검사) |
| `http://127.0.0.1:8000/dashboard/` | SCR-002 검사 기록 · 분석 |
| `http://127.0.0.1:8000/admin/` | SCR-003 관리자 화면 |
| `http://127.0.0.1:8001/health` | AI 서버 상태 |

- AI 서버가 꺼져 있어도 웹 서버는 동작하고, 추론은 "AI 서버에 연결할 수 없습니다." 로 실패 기록됩니다.
- 모델 경로는 환경변수 `MODEL_PATH` 로 바꿀 수 있습니다. (`AI/app/config.py`)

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
