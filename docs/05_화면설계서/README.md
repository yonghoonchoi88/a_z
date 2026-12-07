# 05. 화면 설계서

| 항목 | 내용 |
| --- | --- |
| 버전 | v1.7 (문서 통합: 옛 `02_화면설계서.md` 를 화면별 파일로 나눔 — 교수님: 길어지면 폴더 + README + SCR 별 파일) |
| 작성일 | 2026-12-07 |
| 작성 기준 | 화면마다 ① 화면 기본 정보 ② 화면 구성도(Figma + 번호 설명) ③ 화면 요소 명세서(HTML 태그 · ID) ④ 기능 기본 정보 ⑤ 버튼 클릭 시 동작 설계 ⑥ 화면 상태별 처리 명세서 (수업 6). API 요청 · 응답은 [04 API명세서](../04_API명세서/README.md)를 참조만 함 |
| 원본 | Figma `Desktop - 1` 메인 화면 · `Desktop - 2` 검사 기록 · 분석 (1920 × 1080, 그림은 1280 × 720 으로 내보냄) |
| 관련 문서 | [docs 안내](../README.md) · [01 기능정의서](../01_기능정의서.md)(F-ID) · [04 API명세서](../04_API명세서/README.md) · [07 공통개발규약 6장](../07_공통개발규약.md) |

---

## 1. 화면 목록

| 화면 ID | 화면명 | URL | 파일 | 사용 대상 | 실제 화면 |
| --- | --- | --- | --- | --- | --- |
| SCR-001 | 메인 화면 (회원가입 · 로그인 · AI 검사) | `/` | [SCR-001_메인화면.md](SCR-001_메인화면.md) | 누구나 (검사는 로그인) | <img src="../images/screen_main_real.png" width="240" alt="SCR-001 실제 화면"> |
| SCR-002 | 검사 기록 · 분석 (검사 이력 · 관리자 통계) | `/dashboard/` | [SCR-002_검사기록분석.md](SCR-002_검사기록분석.md) | 로그인한 회원 (관리자는 회원 선택 · 전체) | <img src="../images/screen_dashboard_real.png" width="240" alt="SCR-002 실제 화면"> |
| SCR-003 | 관리자 화면 (Django 기본) | `/admin/` | [SCR-003_관리자화면.md](SCR-003_관리자화면.md) | 관리자 (`is_staff`) | <img src="../images/screen_admin_real.png" width="240" alt="SCR-003 실제 화면"> |

- 정리표의 "회원가입 화면 · 로그인 화면 · AI 검사 화면"은 SCR-001 한 화면에, "검사 이력 화면 · 관리자 통계 화면"은 SCR-002 한 화면에 있습니다. (관리자는 SCR-002 ⑩ 에서 회원 1명 또는 전체)
- 번호 ① ~ ⑱ 은 화면 요소 번호입니다. SCR-001 은 ① ~ ⑧, SCR-002 는 ⑨ ~ ⑱ 을 씁니다. (두 화면에서 겹치지 않음)

## 2. 화면 사이 이동

```mermaid
flowchart LR
    A["SCR-001 메인 화면 /"] -- "⑧ 검사 기록 · 분석 →" --> B["SCR-002 검사 기록 · 분석 /dashboard/"]
    B -- "⑰ 검사 화면으로" --> A
    C["SCR-003 관리자 화면 /admin/"]
    A -. "주소 직접 입력 (관리자, Django 세션 로그인)" .-> C
```

- SCR-001 · SCR-002 는 JWT 토큰(localStorage)을 함께 씁니다. SCR-001 에서 로그인하면 SCR-002 도 로그인 상태입니다.
- SCR-003 은 Django 세션으로 따로 로그인합니다. (API 는 세션으로 통과하지 않음, [06 · 1_실행검증 12장](../06_실행검증및연결도/1_실행검증.md) J5)

## 3. 공통 파일

| 파일 | 역할 | 쓰는 화면 |
| --- | --- | --- |
| `templates/base.html` | 공통 틀 · `axios` · `api.js` 불러오기 | SCR-001 · SCR-002 |
| `static/js/api.js` | 모든 API 요청 (Bearer 토큰 자동 · 401 이면 재발급 후 1번 다시) | SCR-001 · SCR-002 |
| `static/css/style.css` | 공통 색 · 버튼 · 배지 | SCR-001 · SCR-002 |

## 4. 화면 그림

| 파일 | 내용 |
| --- | --- |
| `../images/screen_desktop1_figma.png` | 처음 Figma 초안 (메인 ① ~ ⑤) |
| `../images/screen_main_v1.3.png` · `screen_dashboard_v1.3.png` | 설계 그림 (Figma) |
| `../images/screen_main_real.png` · `screen_dashboard_real.png` · `screen_admin_real.png` | 실제 구현 화면 (2026-12-07, NDA 때문에 김치가 아닌 이미지로 찍음) |
| `../images/scr002_network.png` | 화면 · API 연결 증거 (F12 Network, [06 · 1_실행검증 13장](../06_실행검증및연결도/1_실행검증.md)) |
