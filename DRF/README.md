# DRF — 웹 서버 · API

Django + Django REST Framework 로 만든 웹 서버입니다. (`http://127.0.0.1:8000`) 화면(HTML)과 API 를 함께 제공하고, 검사 요청이 오면 AI 서버(FastAPI, `:8001`)를 불러 결과를 저장합니다.

| 폴더 | 역할 |
| --- | --- |
| `config/` | 설정 · 전체 주소 (`settings.py` 의 JWT · AI 서버 주소 `AI_SERVER_URL`) |
| `accounts/` | 회원가입 · JWT 로그인(발급 · 재발급) · 내 정보 · 회원 목록 |
| `inspections/` | 메인 화면 · AI 검사 요청 · 장치 목록 / 켜기 · 끄기 |
| `ai_gateway/` | AI 서버 연결 — 이미지 읽기 · FastAPI `/predict` 호출 (`aig_load_image` · `aig_analyze_image`) |
| `dashboard/` | 원본(Bronze) · 마트 저장, 검사 기록 · 분석 화면과 조회 API |
| `templates/` · `static/` | 화면 HTML · CSS · JS (`static/js/api.js` 가 모든 API 요청에 Bearer 토큰을 붙임) |

```bash
uv sync
uv run python manage.py migrate            # 테이블 + 기본 장치 · AI 모델 등록
uv run python manage.py createsuperuser    # 관리자 계정
uv run python manage.py runserver
```

- 전체 실행 방법(AI 서버 포함)은 [저장소 README](../README.md) 7장, 설계 · 검증 문서는 [docs](../docs/README.md) 에 있습니다.
- 파일 · 클래스 · 함수별 역할은 [06 · 3_코드구조](../docs/06_실행검증및연결도/3_코드구조.md) 에 있습니다.
