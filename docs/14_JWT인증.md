# 14. JWT 인증

> **v1.7: 이 문서는 모두 옮겼습니다.** 1장 → 01 기능정의서 6장 · 2장 → 03 테이블명세서 8_사용자정보 · 3 · 4장 → 04 API명세서 4_인증API · 5_접근권한 · 5장 → 06 3_코드구조 5장 · 6장 → 06 2_기능구현파이프라인 2장 · 7 · 8장 → 06 1_실행검증 15 · 16장 · 9 · 10장 → 07 공통개발규약 4장. 이 파일은 통합 10단계에서 삭제합니다.

| 항목 | 내용 |
| --- | --- |
| 버전 | v1.5 |
| 작성일 | 2026-12-07 |
| 기준 | 수업 자료 "5. 회원가입 · 로그인과 JWT 인증 기초 이론" 의 STEP 01 ~ 10 · 공통 개발 규약 (15 공통개발규약, v1.5 때 이름은 `JWT_개발규약.md`) |
| 범위 | 세션 로그인 → JWT(Simple JWT) 전환, API views 클래스(`APIView`) 전환, 화면 JS 분리 |
| 관련 문서 | 01 기능요구사항(F-02 · F-03 · F-17) · 02 화면설계서 1장 · 10 데이터검증시나리오 12장(J1 ~ J12) · 13 API명세서 1 · 3장 |

---

## 1. 무엇이 바뀌었나

> v1.7: [`01_기능정의서.md`](01_기능정의서.md) 6장으로 옮겼습니다.

| 항목 | v1.4 (세션) | v1.5 (JWT) |
| --- | --- | --- |
| 로그인 | `POST /accounts/api/login/` → `sessionid` 쿠키 | `POST /accounts/api/token/` → access(10분) · refresh(7일) |
| 이후 요청 | 브라우저가 쿠키를 자동으로 보냄 | `api.js` 가 `Authorization: Bearer <access>` 를 붙임 |
| 서버 확인 | 세션 조회 (`SessionAuthentication`) | 토큰 서명 · 만료 검증 (`JWTAuthentication`) → `request.user` |
| 토큰 만료 | 없음 | access 만료 401 → refresh 로 새 access → 실패한 요청 1번 다시 |
| 로그아웃 | `POST /accounts/api/logout/` (세션 삭제) | 브라우저에서 토큰 2개 삭제 (서버 요청 없음) |
| 로그인 안 함 | 403 | **401** (인증 실패) · 403 은 "권한 없음" 에만 |
| API views | 함수 + `@api_view` · `@permission_classes` | 클래스 `APIView` + `permission_classes = [...]` |
| 화면 JS | `auth.js` 하나 | `signup.js` · `login.js` · `logout.js` (+ `api.js`) |
| 관리자 화면 `/admin/` | 세션 + CSRF | 그대로 (DRF 설정과 상관없음) |

바뀌지 않은 것: User 모델 · ERD · 테이블 · models · serializers(회원가입) · services · admin.py · 응답 JSON 모양 · API 주소(로그인 · 로그아웃 제외)

---

## 2. 사용자 정보 정의서

> v1.7: [`03_테이블명세서/8_사용자정보.md`](03_테이블명세서/8_사용자정보.md) 로 옮겼습니다.

기존 `accounts.User`(AbstractUser) 를 그대로 씁니다. 새 테이블 없음. 회원가입 입력은 피그마 ③ 대로 ID · PW 만 받습니다.

| 항목 | 입력 주체 | 처리 방법 |
| --- | --- | --- |
| username | 사용자 | 150자 이하, 중복 검사 (중복이면 400) |
| password | 사용자 | 4자 이상, `create_user()` 로 해시(`pbkdf2_sha256`) 저장, 응답에 넣지 않음 |
| is_staff | 서버 | 회원가입은 항상 `False` (요청에 넣어도 무시). 관리자로 바꾸는 건 관리자 화면에서만 |
| is_active | 서버 | 기본 `True`. 그만둔 회원은 관리자 화면에서 해제 (비활성이면 로그인 401) |

수업 예시의 `password_confirm` · `email` 은 화면설계서(피그마 ③)에 없어서 넣지 않았습니다.

---

## 3. 인증 API 명세서

> v1.7: [`04_API명세서/4_인증API.md`](04_API명세서/4_인증API.md) 로 옮겼습니다.

| 기능 | 메서드 | 주소 | 입력 | 출력 | 만든 방법 |
| --- | --- | --- | --- | --- | --- |
| 회원가입 | POST | `/accounts/api/signup/` | username · password | 201 `{id, username, message}` | 직접 (`SignupView`) |
| 로그인 | POST | `/accounts/api/token/` | username · password | 200 `{access, refresh}` · 틀리면 401 | 라이브러리 `TokenObtainPairView` |
| 토큰 갱신 | POST | `/accounts/api/token/refresh/` | refresh | 200 `{access}` · 만료 · 잘못됨 401 | 라이브러리 `TokenRefreshView` |
| 내 정보 | GET | `/accounts/api/me/` | Access 헤더 | 200 `{id, username, is_staff}` · 토큰 없음 401 | 직접 (`MeView`) |
| 로그아웃 | - | 브라우저 내부 처리 | - | 토큰 2개 삭제 | `logout.js` |

자세한 오류 문장은 13 API명세서 3장에 있습니다.

---

## 4. 접근 권한 명세서

> v1.7: [`04_API명세서/5_접근권한.md`](04_API명세서/5_접근권한.md) 로 옮겼습니다.

| 기능 | 비로그인 | 일반 | 관리자 | 권한 | 위치 |
| --- | :---: | :---: | :---: | --- | --- |
| 회원가입 · 로그인 · 토큰 갱신 | 가능 | 가능 | 가능 | `AllowAny` / Simple JWT 기본 | accounts |
| 내 정보 (`me`) | 401 | 가능 | 가능 | `IsAuthenticated` | accounts/views.py |
| 검사 (추론) · 장치 목록 | 401 | 가능 | 가능 | `IsAuthenticated` | inspections/views.py |
| 장치 켜기 / 끄기 | 401 | 403 | 가능 | `IsAdminUser` | inspections/views.py |
| 내 이미지 목록 · 상세 · 원본 · 기간 분석 | 401 | 본인 것만 | 모두 | `IsAuthenticated` + 소유자 확인 | dashboard/views.py · serializers.py |
| 다른 회원 · 전체 조회 (`user=번호 / all`) | 401 | 403 | 가능 | `IsAuthenticated` + `RecordQuerySerializer` | dashboard |
| 회원 목록 | 401 | 403 | 가능 | `IsAdminUser` | accounts/views.py |
| 관리자 화면 `/admin/` | 로그인 화면 | 로그인 화면 | 가능 | `is_staff` (세션) | accounts/admin.py |

- 401 = 누구인지 모름(토큰 없음 · 만료 · 잘못됨), 403 = 누구인지는 알지만 권한 없음.
- 화면에서 버튼을 숨기는 것(예: 일반 회원의 ⑥ 체크박스 회색)은 편의일 뿐이고, 실제 차단은 서버의 `permission_classes` 가 합니다. (10 데이터검증시나리오 J7)

---

## 5. 파일별 역할

| 파일 | 직접 작성 / 라이브러리 | 내용 |
| --- | --- | --- |
| `pyproject.toml` | 라이브러리 | `djangorestframework-simplejwt` (`uv add`) |
| `config/settings.py` | 설정 | `INSTALLED_APPS` 에 `rest_framework_simplejwt`, `REST_FRAMEWORK` 인증 = `JWTAuthentication` 만, `SIMPLE_JWT` (access 10분 · refresh 7일 · `Bearer`) |
| `accounts/urls.py` | 라이브러리 연결 | `api/token/` → `TokenObtainPairView`, `api/token/refresh/` → `TokenRefreshView` |
| `accounts/views.py` | 직접 | `SignupView` · `MeView` · `UserListView` (클래스) |
| `inspections/views.py` | 직접 | `InferenceView` · `DeviceListView` · `DeviceStateView` (화면 `main_page` 는 함수 그대로) |
| `dashboard/views.py` | 직접 | `ImageListView` · `ImageDetailView` · `ImageFileView` · `SummaryView` |
| `static/js/api.js` | 직접 | 토큰 보관(`saveTokens` · `getAccessToken` · `clearTokens`), 요청에 Bearer 첨부, 401 → 재발급 → 1번 다시 |
| `static/js/signup.js` · `login.js` · `logout.js` | 직접 | ③ 회원가입 · ④ 로그인(토큰 저장 · `me` 확인 · 화면 바꾸기) · 로그아웃(토큰 삭제) |
| `templates/inspections/main.html` | 직접 | script 순서 api → signup → login → logout → device → inference |

---

## 6. 파이프라인

### 6-1. 로그인 → 업무 API (STEP 04 ~ 08)

```mermaid
flowchart TD
    A["④ 로그인 버튼<br/>login.js"] --> B["POST /accounts/api/token/<br/>TokenObtainPairView"]
    B -- "틀림 401" --> X["알림 · 토큰 저장 안 함"]
    B -- "200 access · refresh" --> C["localStorage<br/>access_token · refresh_token"]
    C --> D["api.js 요청 인터셉터<br/>Authorization: Bearer access"]
    D --> E["DRF JWTAuthentication<br/>서명 · 만료 검증 → request.user"]
    E -- "토큰 없음 · 잘못됨" --> R401["401"]
    E --> F{"permission_classes"}
    F -- "IsAuthenticated · IsAdminUser · 소유자 확인 실패" --> R403["403"]
    F -- "통과" --> G["기존 view → service<br/>(검사 · 조회 그대로)"]
    G --> OK["200 · 201 · 409 · 503"]
```

### 6-2. access 만료 → 자동 재발급 (STEP 09)

```mermaid
sequenceDiagram
    participant JS as 화면 (api.js)
    participant API as DRF 업무 API
    participant T as /accounts/api/token/refresh/
    JS->>API: 요청 + Bearer (만료된 access)
    API-->>JS: 401
    Note over JS: 403 이면 여기서 끝 (재발급 안 함)
    JS->>T: refresh 보냄 (동시 요청이어도 1번만)
    alt refresh 유효
        T-->>JS: 200 새 access
        Note over JS: access_token 교체
        JS->>API: 같은 요청 1번만 다시
        API-->>JS: 200
    else refresh 만료 · 잘못됨
        T-->>JS: 401
        Note over JS: 토큰 2개 삭제 → 로그인 칸
    end
```

### 6-3. 로그아웃 (STEP 10)

```mermaid
flowchart LR
    A["로그아웃 버튼<br/>logout.js"] --> B["access_token 삭제"]
    B --> C["refresh_token 삭제"]
    C --> D["로그인 칸으로<br/>(renderAuth false)"]
    D --> E["토큰 없이 업무 API → 401"]
```

---

## 7. STEP 01 ~ 10 진행 기록 (간략)

| STEP | 한 일 | 파일 | 완료 기준 | 결과 · 커밋 |
| --- | --- | --- | --- | --- |
| 01 | 기존 프로젝트 분석 (이미 된 것 · 새로 · 고칠 것 · 유지) | - | 작성 · 수정 · 유지 파일 구분, 권한 구분 | 노트 작성. 결정: ID · PW 유지, 주소 `/accounts/api/` 유지, 로그인 칸은 메인 화면 안, JS 3개로 분리, views 클래스로 |
| 02 | accounts 앱 확인 | - | 서버 정상, 기존 기능 유지 | 이미 있음 (앱 · 등록 · urls · `AUTH_USER_MODEL`) |
| 03 | 회원가입 → `SignupView`, `signup.js` 분리 | accounts views · urls, signup.js, auth.js, main.html | 201 · 해시 · 중복 400 · 일반 회원 | ✅ `dd2e1bc` |
| 04 | Simple JWT 설치 · 로그인 토큰 발급 | pyproject, settings, accounts/urls | 200 access · refresh, 틀리면 401 | ✅ `4844af2` |
| 05 · 06 | 토큰 저장(`login.js`) · Bearer 전송(`api.js`) · `MeView` · 세션 인증 뺌 | api.js, login.js, auth.js, main.html, accounts views · urls, settings | localStorage 2개, `Authorization` 헤더, `me` 200 / 401 | ✅ `d51eaef` (화면 구조상 05 · 06 을 한 번에) |
| 07 | inspections views 클래스 전환 | inspections views · urls | 토큰 있으면 200, 없으면 401, 전 · 후 응답 같음 | ✅ `324eb45` · `da1aed7` |
| 08 | dashboard 조회 4개 · 회원 목록 클래스 전환 | dashboard views · urls, accounts views · urls | 일반 → 관리자 API 403, 남의 기록 403, 관리자 200 | ✅ `384e702` |
| 09 | 토큰 재발급 `TokenRefreshView` · 401 자동 재발급 | accounts/urls, api.js, login.js | 만료 → refresh → 다시 200, 403 재발급 안 함, 무한 반복 없음 | ✅ `6549834` |
| 10 | 로그아웃 `logout.js`, 세션 `login_api` · `logout_api` · `LoginSerializer` · `auth.js` 삭제 | logout.js, main.html, accounts views · serializers · urls | 토큰 삭제 · 로그인 칸 · 401 | ✅ `89915f4` |

STEP 마다 제 쪽 복사본에서 `check` · pyright · curl · 브라우저 자동 테스트로 먼저 확인한 뒤 붙여넣고, 올라간 코드를 확인한 코드와 비교했습니다. (10 데이터검증시나리오 12장)

---

## 8. 증거 사진

사진은 `images/jwt/` 에 있습니다. 모두 개발 서버(`127.0.0.1:8000`)에서 찍었고, 토큰은 개발용(10분 · 7일 만료)입니다. 검사 화면 사진에 김치 이미지(NDA)는 없습니다.

### STEP 03 회원가입

| 회원가입 201 (응답) | 비밀번호 해시 · 일반 회원 (관리자 화면) |
| --- | --- |
| ![회원가입 201](images/jwt/jwt_s03_signup_201.png) | ![비밀번호 해시](images/jwt/jwt_s03_hash.png) |

### STEP 04 로그인 · JWT 발급

![로그인 200 · 틀리면 401](images/jwt/jwt_s04_login_200_401.png)

- 위: 200 `refresh` · `access`. 아래: 틀린 비밀번호 401 · `WWW-Authenticate: Bearer`

### STEP 05 · 06 토큰 저장 · 전송

| localStorage 에 토큰 2개 | `me` 요청의 Bearer 헤더 · 응답 |
| --- | --- |
| ![localStorage](images/jwt/jwt_s05_localstorage.png) | ![Bearer · me](images/jwt/jwt_s06_bearer_me.png) |

- 요청 헤더의 `Cookie` 에 예전 `sessionid` 가 남아 있지만 API 는 세션 인증을 빼서 Bearer 로만 확인합니다. (10 데이터검증시나리오 J5)

### STEP 07 업무 API (inspections)

| 토큰 있음 → 200 | 토큰 없음 → 401 |
| --- | --- |
| ![200](images/jwt/jwt_s07_200.png) | ![401](images/jwt/jwt_s07_401.png) |

### STEP 08 관리자 권한 · 본인 데이터

| 일반 회원 → 403 | 관리자 → 200 |
| --- | --- |
| ![403](images/jwt/jwt_s08_403.png) | ![200](images/jwt/jwt_s08_admin_200.png) |

### STEP 09 토큰 재발급

| access 만료 → refresh 200 → 다시 200 | refresh 도 잘못됨 → 401 → 로그인 칸 |
| --- | --- |
| ![재발급](images/jwt/jwt_s09_refresh.png) | ![재발급 실패](images/jwt/jwt_s09_fail.png) |

- 만료를 기다리지 않고 localStorage 의 `access_token` 값을 바꿔서 같은 401 을 만들었습니다.

### STEP 10 로그아웃

| 로그아웃 → 토큰 삭제 · 로그인 칸 | 로그아웃 후 업무 API → 401 |
| --- | --- |
| ![로그아웃](images/jwt/jwt_s10_logout.png) | ![401](images/jwt/jwt_s10_401.png) |

---

## 9. 보안 메모

> v1.7: 9 · 10장은 [`07_공통개발규약.md`](07_공통개발규약.md) 4장으로 옮겼습니다. 나머지 장은 통합 4 · 7 · 8단계에서 옮깁니다.

| 항목 | 지금 | 운영에서 |
| --- | --- | --- |
| 토큰 저장 | localStorage (교육용, F12 로 보임) | XSS 에 약함 → HTTPS + HttpOnly 쿠키 등 검토 |
| CSRF | API 는 헤더 인증이라 CSRF 영향 적음. 관리자 화면 · 메인 화면의 CSRF 보호는 그대로 둠 | 그대로 |
| 로그아웃 | 브라우저에서 토큰 삭제. 이미 복사된 access 는 만료(10분) 전까지 유효 (J12) | refresh 블랙리스트(`token_blacklist`) 로 서버에서도 무효화 |
| 토큰 내용 | `token_type` · `user_id` · `exp` 만 (서명만, 암호화 아님) | 민감한 정보 넣지 않음 |
| 토큰이 있다 ≠ 로그인 | 화면은 `me` 로 서버 검증 후에만 로그인 상태로 표시 | 그대로 |
| 비밀번호 · 토큰 로그 | 서버 로그에 출력하지 않음 | 그대로 |

---

## 10. 남은 일

| 항목 | 내용 |
| --- | --- |
| 5단계 화면 `/dashboard/` | 아직 GitHub 에 없음(문서만 v1.4). 붙일 때 JWT 방식으로: `dashboard.js` 는 `api` 로 호출하고, ⑫ 원본 이미지는 `<img src>` 대신 Bearer 를 붙여 받은 뒤 그림 (주소창 · `<img>` 는 토큰을 못 붙임 → 401) |
| 최종 리팩토링 | 15 공통개발규약 11장 "최종 코드 리뷰 · 리팩토링" 으로 점검 (예: 이제 필요 없는 `main_page` 의 `ensure_csrf_cookie` · api.js 의 `X-CSRFToken` 유지 여부 결정) |
| 심화 | refresh 블랙리스트, HttpOnly 쿠키 저장 |
