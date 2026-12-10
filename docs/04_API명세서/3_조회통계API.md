# 04-3. 관리자 통계 API (조회 · 기간 분석)

| 항목 | 내용 |
| --- | --- |
| 문서 | 04 API명세서 — [API 목록](README.md) |
| 버전 | v1.10 |
| 작성일 | 2026-12-10 |
| 관련 문서 | [01 기능정의서](../01_기능정의서.md)(F-ID) · [03 · 4_KPI](../03_테이블명세서/4_KPI.md) · [06 · 2-2_데이터파이프라인](../06_실행검증및연결도/2-2_데이터파이프라인.md)(R 단계) · [06 · 1-1_실행검증 9 · 10장](../06_실행검증및연결도/1-1_실행검증.md) |

상태 표시: ✅ 구현됨 · **API ID**(API-3-1 ~ API-6-2)는 v1.6 부터 쓰던 번호에 `API-` 를 붙인 것입니다. (v1.9) ([README 1장](README.md))

---

## 5. 조회 · 기간 분석 (`dashboard`) ✅

### 5-0. 조회 조건 (API-5-1 · API-5-4 공통 쿼리 파라미터) ✅

| 파라미터 | 형식 | 기본값 | 규칙 |
| --- | --- | --- | --- |
| from | `YYYY-MM-DD` | 없음 (처음부터) | 한국시간 날짜. 이 날 00:00 부터 포함. `2000-01-01` ~ `2099-12-31` (v1.10 · RF37) |
| to | `YYYY-MM-DD` | 없음 (지금까지) | 한국시간 날짜. 이 날 23:59:59 까지 포함. `2000-01-01` ~ `2099-12-31` (v1.10 · RF37) |
| user | 회원 번호 또는 `all` | 본인 | 일반 사용자는 본인 번호만 가능. 관리자는 아무 회원 번호 또는 `all`. 회원 번호는 `0` ~ `9` 숫자만 (`²` 같은 숫자 모양 글자는 번호가 아님), 앞의 0 은 무시 (`01` = 1번) (v1.10 · RF38) |

- 값이 빈 파라미터(`?from=&to=`)는 보내지 않은 것으로 봅니다. 화면의 빈 입력칸을 그대로 보내도 됩니다.
- 날짜는 달 · 일 앞의 0 을 빼도 받습니다 (`2026-2-3` = `2026-02-03`). 없는 날짜(`2026-02-30`)는 형식 오류입니다. (v1.10 · RF41)
- 오류가 여러 개면 형식 오류(400)를 먼저 돌려줍니다. 예: 일반 사용자의 `?user=all&from=bad` → 400 `from`. (v1.10 · RF41)

| 코드 | 경우 | 응답 |
| --- | --- | --- |
| 400 | 날짜 형식 오류 | `{"from": ["날짜는 YYYY-MM-DD 형식이어야 합니다."]}` |
| 400 | 날짜가 `2000-01-01` ~ `2099-12-31` 밖 (`from` · `to` 중 밖인 쪽) | `{"to": ["날짜는 2000-01-01 ~ 2099-12-31 사이여야 합니다."]}` |
| 400 | 시작일이 종료일보다 늦음 | `{"to": ["종료일은 시작일과 같거나 뒤여야 합니다."]}` |
| 400 | 없는 회원 번호 · 숫자(`0` ~ `9`)도 `all` 도 아님 (관리자) | `{"user": ["없는 회원입니다."]}` |
| 403 | 일반 사용자가 다른 회원 번호 또는 `all` | `{"detail": "다른 회원의 기록은 볼 수 없습니다."}` |
| 401 | 토큰 없음 (만료 · 잘못된 토큰은 API-3-4 의 `token_not_valid` 응답) | `{"detail": "자격 인증 데이터가 제공되지 않았습니다."}` |

### API-5-1. 이미지 목록 `GET /dash/api/images/?from=&to=&user=&page=&page_size=` ✅

최신순. 실패한 검사도 포함합니다. 15건씩 페이지로 나눕니다. (v1.6.2) 읽는 테이블: 추론 시도 · 추론 결과 ([06 · 2-2_데이터파이프라인 6-2 R1](../06_실행검증및연결도/2-2_데이터파이프라인.md))

```json
// 200
{
  "count": 4,
  "next": null,
  "previous": null,
  "results": [
    {
      "attempt_id": 4,
      "requested_at": "2026-12-04T13:05:12.345678+09:00",
      "username": "user01",
      "file_name": "t.jpg",
      "device_code": "web-upload",
      "is_device_on": true,
      "status": "FAILED",
      "error_message": "AI 서버에 연결할 수 없습니다.",
      "decision": null,
      "box_count": null
    },
    {
      "attempt_id": 1,
      "requested_at": "2026-12-04T13:01:02.123456+09:00",
      "username": "user01",
      "file_name": "kimchi.jpg",
      "device_code": "web-upload",
      "is_device_on": true,
      "status": "SUCCESS",
      "error_message": null,
      "decision": "NG",
      "box_count": 3
    }
  ]
}
```

- 화면 배지: `status = FAILED` → **실패** (이유 = `error_message`), `decision = OK` → 정상, `NG` → 이물 검출
- `count` 는 이 페이지가 아니라 조회 조건에 맞는 **전체** 건수입니다. 페이지 수 = `count ÷ page_size` 올림.
- `next` · `previous` 는 다음 · 이전 페이지 주소 (없으면 `null`). 화면은 이 주소 대신 `page` 번호로 요청합니다.

| 파라미터 | 형식 | 기본값 | 규칙 |
| --- | --- | --- | --- |
| page | 1 이상 정수 | 1 | 조회 조건(5-0)과 함께 보냄 |
| page_size | 정수 | 15 | 최대 50 (더 크게 보내도 50). 0 · 음수 · 숫자가 아니면 15 (v1.10 · RF41) |

| 코드 | 경우 | 응답 |
| --- | --- | --- |
| 404 | 없는 페이지 (`page=99`) · 숫자가 아님 (`page=abc`) | `{"detail": "페이지가 유효하지 않습니다."}` |

- 결과가 0건이어도 `page=1` 은 200 (`count: 0`, `results: []`) 입니다.
- 페이지 나누기 클래스: `dashboard/paginations.py` 의 `DashImagePagination`. `settings.py` 의 `DEFAULT_PAGINATION_CLASS` 는 쓰지 않습니다. (`APIView` 에는 적용되지 않음 → view 안에서 직접 호출)

### API-5-2. 이미지 1장 상세 `GET /dash/api/images/<attempt_id>/` ✅

읽는 테이블: 추론 시도 · 추론 결과 · 상세 결과 ([06 · 2-2_데이터파이프라인 6-2 R2](../06_실행검증및연결도/2-2_데이터파이프라인.md)) · 지표 계산은 [03 · 4_KPI 4장](../03_테이블명세서/4_KPI.md)

```json
// 200 (성공한 검사)
{
  "attempt_id": 1,
  "requested_at": "2026-12-04T13:01:02.123456+09:00",
  "username": "user01",
  "file_name": "kimchi.jpg",
  "file_url": "/dash/api/images/1/file/",
  "device_code": "web-upload",
  "is_device_on": true,
  "model_key": "kimchi-yolo11-exp001",
  "status": "SUCCESS",
  "error_message": null,
  "result": {
    "decision": "NG",
    "box_count": 3,
    "inference_ms": 85.3,
    "max_confidence": 0.91,
    "min_confidence": 0.64,
    "avg_confidence": 0.7733,
    "boxes": [
      {"label": "plastic_stone_metal", "confidence": 0.91, "x1": 120.0, "y1": 80.0, "x2": 180.0, "y2": 140.0},
      {"label": "plastic_stone_metal", "confidence": 0.77, "x1": 400.0, "y1": 300.0, "x2": 450.0, "y2": 360.0},
      {"label": "insect", "confidence": 0.64, "x1": 900.0, "y1": 500.0, "x2": 930.0, "y2": 520.0}
    ],
    "classes": [
      {"label": "plastic_stone_metal", "box_count": 2, "avg_confidence": 0.84, "max_confidence": 0.91, "min_confidence": 0.77},
      {"label": "insect", "box_count": 1, "avg_confidence": 0.64, "max_confidence": 0.64, "min_confidence": 0.64}
    ]
  }
}
```

- 실패한 검사는 `"status": "FAILED"`, `error_message` 에 이유, `"result": null` 입니다. 원본 이미지(`file_url`)는 실패해도 있습니다.
- 박스 0개 검사는 `box_count: 0`, 확신도 3개 `null`, `boxes` · `classes` 는 빈 목록입니다.
- 확신도 요약 값(`max_confidence` · `min_confidence` · `avg_confidence` · `classes` 의 확신도)은 **소수 넷째 자리**로 반올림합니다. 박스의 `confidence` 는 좌표와 같이 저장된 값 그대로입니다. (v1.10 · RF40)
- `classes` 는 박스 많은 순 (같으면 이름순) 입니다. 같은 검사의 값은 검사 마트 · 클래스별 마트와 같습니다. ([06 · 1-1_실행검증 V10](../06_실행검증및연결도/1-1_실행검증.md))

| 코드 | 경우 | 응답 |
| --- | --- | --- |
| 403 | 일반 사용자가 남의 검사 | `{"detail": "다른 회원의 기록은 볼 수 없습니다."}` |
| 404 | 없는 추론 번호 | `{"detail": "검사 기록을 찾을 수 없습니다."}` |

### API-5-3. 원본 이미지 파일 `GET /dash/api/images/<attempt_id>/file/` ✅

| 항목 | 내용 |
| --- | --- |
| 응답 | 200, 이미지 바이트. `Content-Type` = 업로드 때 형식 (`raw_payload.content_type`, 없으면 파일 확장자로 판단) |
| 읽는 곳 | 레이크하우스 원본 `object_uri` → `DRF/media/raw/...` 파일 ([06 · 2-2_데이터파이프라인 6-2 R3](../06_실행검증및연결도/2-2_데이터파이프라인.md)) |
| 공개 주소 | `/media/...` 는 열지 않습니다. 이 API 로만 받습니다. (F-22) |

| 코드 | 경우 | 응답 |
| --- | --- | --- |
| 403 | 일반 사용자가 남의 검사 | `{"detail": "다른 회원의 기록은 볼 수 없습니다."}` |
| 404 | 없는 추론 번호 · 원본 기록이나 파일이 없음 | `{"detail": "원본 이미지를 찾을 수 없습니다."}` |

### API-5-4. 기간 분석 `GET /dash/api/summary/?from=&to=&user=` ✅

읽는 테이블: 검사 마트 · 클래스별 마트만 ([06 · 2-2_데이터파이프라인 6-2 R4](../06_실행검증및연결도/2-2_데이터파이프라인.md)) · 계산식은 [03 · 4_KPI 1 · 2장](../03_테이블명세서/4_KPI.md)

```json
// 200 (예: [06 · 1-1_실행검증 9장](../06_실행검증및연결도/1-1_실행검증.md) P1 ~ P4 를 한 뒤)
{
  "from": "2026-12-04",
  "to": "2026-12-04",
  "user": {"id": 2, "username": "user01"},
  "inspection": {
    "total": 4,
    "success": 2,
    "ok": 0,
    "ng": 2,
    "failed": 2,
    "failed_device_off": 1,
    "failed_ai_server": 1,
    "box_count": 6
  },
  "rates": {
    "ng_rate": 100.0,
    "failed_rate": 50.0,
    "avg_confidence": 0.7733,
    "avg_inference_ms": 85.3
  },
  "daily": [
    {"date": "2026-12-04", "total": 4, "ok": 0, "ng": 2, "failed": 2}
  ],
  "classes": [
    {"label": "plastic_stone_metal", "box_count": 4, "avg_confidence": 0.84, "max_confidence": 0.91, "min_confidence": 0.77},
    {"label": "insect", "box_count": 2, "avg_confidence": 0.64, "max_confidence": 0.64, "min_confidence": 0.64}
  ]
}
```

| 응답 필드 | KPI ([03 · 4_KPI 1장](../03_테이블명세서/4_KPI.md)) | 쓰는 기능 |
| --- | --- | --- |
| from · to | 조회 기간 (안 보냈으면 `null`) | F-13 |
| user | 조회한 회원, 관리자가 전체를 보면 `"all"` | F-21 |
| inspection.total · success | 전체 검사 요청 수 · 성공 검사 수 | F-13 |
| inspection.ok · ng · failed | 정상 · 불량 판정 수 · 작업 실패 수 | F-13 |
| inspection.failed_device_off · failed_ai_server | 장치 꺼짐 실패 수 · AI 서버 장애 등 실패 수 | F-13 |
| inspection.box_count | 검출 이물 수 | F-13 |
| daily[] | 일별 검사 수 (한국시간 날짜, 검사가 있는 날만) | F-13 |
| rates.ng_rate · failed_rate | 불량 판정률 · 작업 실패율 (%) | F-14 |
| rates.avg_confidence | 전체 평균 확신도 (박스 가중, 0 ~ 1) | F-14 |
| rates.avg_inference_ms | 평균 추론 시간 (ms, 소수 첫째 자리) | F-14 |
| classes[] | 이물 종류별 검출 수 · 클래스별 평균 · 최고 · 최저 확신도 (박스 많은 순) | F-15 |

- 검사가 0건이면 개수는 0, 비율 · 평균은 `null`, `daily` · `classes` 는 빈 목록입니다.
- 오류는 5-0 과 같습니다.
- 장치 · 모델 · 회원별 현황(F-23)은 나중에 이 API 에 필드를 추가하거나 별도 API 로 만듭니다.

---

## 3. 회원 (`accounts`) — 관리자용 회원 목록

### API-3-5. 회원 목록 `GET /acc/api/users/` ✅

관리자가 이미지 목록 · 기간 분석에서 회원을 고를 때 씁니다. 아이디순.

```json
// 200
[
  {"id": 1, "username": "admin", "is_staff": true},
  {"id": 2, "username": "user01", "is_staff": false}
]
```

| 코드 | 경우 | 응답 |
| --- | --- | --- |
| 401 | 토큰 없음 (만료 · 잘못된 토큰은 API-3-4 의 `token_not_valid` 응답) | `{"detail": "자격 인증 데이터가 제공되지 않았습니다."}` |
| 403 | 일반 사용자 | `{"detail": "이 작업을 수행할 권한이 없습니다."}` |

---

## 검증

| API | 검증 ([06 · 1-1_실행검증](../06_실행검증및연결도/1-1_실행검증.md)) |
| --- | --- |
| API-3-5 · API-5-1 ~ API-5-4 조회 | 10장 Q1 ~ Q13 |
