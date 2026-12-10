# 04-4. 회원가입 · JWT 인증 API

| 항목 | 내용 |
| --- | --- |
| 문서 | 04 API명세서 — [API 목록](README.md) |
| 버전 | v1.10 |
| 작성일 | 2026-12-10 |
| 관련 문서 | [01 기능정의서](../01_기능정의서.md)(F-01 · F-02 · F-03 · F-17) · [01 기능정의서 6장](../01_기능정의서.md) · [06 · 1-2_인증화면AI검증 12장](../06_실행검증및연결도/1-2_인증화면AI검증.md)(J1 ~ J12) |

상태 표시: ✅ 구현됨 · **API ID**(API-3-1 ~ API-6-2)는 v1.6 부터 쓰던 번호에 `API-` 를 붙인 것입니다. (v1.9) ([README 1장](README.md))

---

## 요약

| 기능 | 메서드 | 주소 | 입력 | 출력 | 만든 방법 |
| --- | --- | --- | --- | --- | --- |
| 회원가입 | POST | `/acc/api/signup/` | username · password | 201 `{id, username, message}` | 직접 (`AccSignupView`) |
| 로그인 | POST | `/acc/api/token/` | username · password | 200 `{access, refresh}` · 틀리면 401 | 라이브러리 `TokenObtainPairView` |
| 토큰 갱신 | POST | `/acc/api/token/refresh/` | refresh | 200 `{access}` · 만료 · 잘못됨 401 | 라이브러리 `TokenRefreshView` |
| 내 정보 | GET | `/acc/api/me/` | Access 헤더 | 200 `{id, username, is_staff}` · 토큰 없음 401 | 직접 (`AccMeView`) |
| 로그아웃 | - | 브라우저 내부 처리 | - | 토큰 2개 삭제 | `logout.js` |

자세한 요청 · 응답 · 오류 문장은 아래 API-3-1 ~ API-3-4 에 있습니다.

---

## 3. 회원 (`accounts`)

### API-3-1. 회원가입 `POST /acc/api/signup/` ✅

| 요청 필드 | 형식 | 필수 | 규칙 |
| --- | --- | --- | --- |
| username | 문자열 | O | 150자 이하, 중복 불가 (**대 · 소문자만 달라도 중복**), 글자(한글 포함) · 숫자 · `@ . + - _` 만. 앞뒤 공백은 지우고, 전각 문자는 반각으로 바꿔서(NFKC, 예: `ｕｓｅｒ01` → `user01`) 검사 · 저장 ([07 4장](../07_공통개발규약.md) · v1.10) |
| password | 문자열 | O | 4자 이상. 해시로만 저장, 응답에 넣지 않음 |

```json
// 요청
{"username": "user01", "password": "pw12345!"}

// 201
{"id": 2, "username": "user01", "message": "회원가입이 완료되었습니다."}
```

| 코드 | 경우 | 응답 |
| --- | --- | --- |
| 400 | 아이디 중복 (대 · 소문자만 다른 경우 · 동시에 같은 아이디로 가입한 경우 포함, v1.10) | `{"username": ["이미 사용 중인 아이디입니다."]}` |
| 400 | 아이디에 쓸 수 없는 글자 (공백 · `<` · `!` 등, v1.10) | `{"username": ["유효한 사용자 이름을 입력하세요. 문자, 숫자, @/./+/-/_만 사용할 수 있습니다."]}` |
| 400 | 비밀번호 4자 미만 | `{"password": ["이 필드의 글자 수가 적어도 4 이상인지 확인하세요."]}` |
| 400 | 필드 누락 | `{"username": ["이 필드는 필수 항목입니다."], "password": ["이 필드는 필수 항목입니다."]}` |

### API-3-2. 로그인 (JWT 발급) `POST /acc/api/token/` ✅

Simple JWT 의 `TokenObtainPairView` 를 그대로 연결했습니다. (직접 작성한 코드 없음)

| 요청 필드 | 형식 | 필수 |
| --- | --- | --- |
| username | 문자열 | O |
| password | 문자열 | O |

```json
// 200
{"refresh": "eyJhbGciOiJIUzI1NiIs...", "access": "eyJhbGciOiJIUzI1NiIs..."}
```

| 코드 | 경우 | 응답 |
| --- | --- | --- |
| 401 | 아이디 · 비밀번호 틀림 · 비활성 회원 | `{"detail": "지정된 자격 증명에 해당하는 활성화된 사용자를 찾을 수 없습니다"}` |
| 400 | 필드 누락 | `{"username": ["이 필드는 필수 항목입니다."], "password": ["이 필드는 필수 항목입니다."]}` |

- 토큰 안에는 `token_type` · `user_id` · 만료 시각(`exp`)만 들어 있고 비밀번호는 없습니다. 서명만 되어 있고 암호화는 안 되어 있으니 민감한 정보를 넣지 않습니다.
- 화면(`login.js`)은 200 일 때만 두 토큰을 localStorage 에 저장하고, 이어서 API-3-4 로 사용자 이름 · `is_staff` 를 받습니다.

### API-3-3. access 재발급 `POST /acc/api/token/refresh/` ✅

Simple JWT 의 `TokenRefreshView`. access 가 만료(401)되면 `api.js` 가 자동으로 부릅니다.

```json
// 요청
{"refresh": "eyJhbGciOiJIUzI1NiIs..."}

// 200
{"access": "eyJhbGciOiJIUzI1NiIs..."}
```

| 코드 | 경우 | 응답 |
| --- | --- | --- |
| 401 | refresh 만료 | `{"detail": "Token is expired", "code": "token_not_valid"}` |
| 401 | refresh 가 잘못됨 | `{"detail": "Token is invalid", "code": "token_not_valid"}` |
| 401 | access 를 refresh 자리에 보냄 | `{"detail": "잘못된 토큰 타입입니다", "code": "token_not_valid"}` |
| 400 | `refresh` 누락 | `{"refresh": ["이 필드는 필수 항목입니다."]}` |

- 재발급도 401 이면 화면은 토큰 2개를 지우고 로그인 칸으로 돌아갑니다. 403 에서는 재발급하지 않습니다. (토큰 문제가 아니라 권한 문제)

### API-3-4. 내 정보 · 로그인 상태 확인 `GET /acc/api/me/` ✅

화면이 처음 열릴 때와 로그인 직후에 부릅니다. 토큰이 브라우저에 있어도 서버가 검증해야 로그인 상태로 봅니다.

```json
// 200
{"id": 2, "username": "user01", "is_staff": false}
```

| 코드 | 경우 | 응답 |
| --- | --- | --- |
| 401 | 토큰 없음 (또는 `Bearer ` 없이 토큰만) | `{"detail": "자격 인증 데이터가 제공되지 않았습니다."}` |
| 401 | access 만료 · 잘못됨 | `{"detail": "이 토큰은 모든 타입의 토큰에 대해 유효하지 않습니다", "code": "token_not_valid", "messages": [{"token_class": "AccessToken", "token_type": "access", "message": "Token is expired"}]}` (잘못된 토큰이면 `"Token is invalid"`) |

- v1.4 까지는 로그인 전에도 200 `{"is_authenticated": false}` 였습니다. v1.5 부터 토큰이 없으면 401 이고, 화면은 토큰이 없으면 아예 부르지 않습니다.

---

## 검증

| API | 검증 ([06 · 1-2_인증화면AI검증](../06_실행검증및연결도/1-2_인증화면AI검증.md)) |
| --- | --- |
| API-3-1 ~ API-3-4 회원 · JWT | 이 문서의 응답 예시 (2026-12-07 실행) · [06 · 1-2_인증화면AI검증 12장](../06_실행검증및연결도/1-2_인증화면AI검증.md) J1 ~ J12 |
