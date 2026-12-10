import hashlib
import mimetypes
from datetime import datetime, time, timedelta
from pathlib import Path

from django.conf import settings
from django.db.models import Avg, Count, F, FloatField, Max, Min, Q, Sum
from django.db.models.functions import TruncDate
from django.utils import timezone
from django.utils.text import get_valid_filename

from inspections.models import InspInferenceAttempt, InspInferenceResult

from .models import DashClassMart, DashInspectionMart, DashLakehouseRaw

# 원본 파일 이름(추론 번호 뒤)의 최대 길이 — 리눅스 파일 이름 한도 255바이트에서 "<추론 번호>_" 자리를 남김 (RF31)
RAW_NAME_MAX_BYTES = 200


def _dash_cut_name(name: str) -> str:
    """
    저장용 파일 이름을 RAW_NAME_MAX_BYTES 이하로 자름 (RF31)
    - 바이트 기준 (한글 1자 = 3바이트) · 확장자는 남기고 앞부분만 자름 · 글자 중간에서 자르지 않음
    - 원래 이름은 추론 시도 file_name · 원본 raw_payload 에 그대로 남음
    """
    if len(name.encode()) <= RAW_NAME_MAX_BYTES:
        return name
    suffix = Path(name).suffix
    if len(suffix.encode()) > 20:   # 확장자가 비정상적으로 길면 확장자도 이름처럼 자름
        suffix = ""
    stem = name[: len(name) - len(suffix)]
    room = RAW_NAME_MAX_BYTES - len(suffix.encode())
    return stem.encode()[:room].decode(errors="ignore") + suffix


def dash_save_raw(attempt: InspInferenceAttempt, image_file) -> DashLakehouseRaw:
    """
    [원본 저장 · Bronze] 업로드 이미지 1장 → 파일 1개 + 원본 1줄

    - 파일 : media/raw/YYYY/MM/DD/<추론 번호>_<원래 파일명>  (날짜는 한국시간)
    → 추론 번호를 붙여서 같은 이름의 파일이 겹치지 않음
    → 파일명이 200바이트를 넘으면 앞부분만 (확장자는 남김 · RF31)
    - 파일을 쓰면서 SHA-256 해시를 같이 계산 (한 번만 읽음)
    - raw_payload : 업로드 요청 정보 그대로 (파일명, 크기, 형식)
    """
    day = timezone.localtime(attempt.requested_at).strftime("%Y/%m/%d")
    safe_name = _dash_cut_name(get_valid_filename(Path(image_file.name).name))   # 경로 · 특수문자 제거 · 길이 자름
    target = Path(settings.MEDIA_ROOT) / "raw" / day / f"{attempt.pk}_{safe_name}"
    target.parent.mkdir(parents=True, exist_ok=True)

    sha256 = hashlib.sha256()
    try:
        with open(target, "wb") as f:
            for chunk in image_file.chunks():    # chunks() 는 처음 위치부터 읽음
                f.write(chunk)
                sha256.update(chunk)

        return DashLakehouseRaw.objects.create(
            attempt=attempt,
            object_uri=target.relative_to(settings.BASE_DIR).as_posix(),   # "media/raw/2026/12/04/12_kimchi.jpg"
            file_sha256=sha256.hexdigest(),
            raw_payload={
                "file_name": image_file.name,
                "size": image_file.size,
                "content_type": getattr(image_file, "content_type", None),
            },
        )
    except Exception:
        target.unlink(missing_ok=True)   # 쓰다가 · 기록하다가 실패하면 파일도 지움 (RF49)
        raise


def dash_remove_raw_file(raw: DashLakehouseRaw) -> None:
    """
    [원본 파일 지우기] 검사 기록 저장이 중간에 실패해 DB 가 되돌려졌을 때, 이미 쓴 원본 파일을 지움 (RF49)
    - DB 는 트랜잭션으로 되돌아가지만 디스크 파일은 따로 지워야 함
    """
    (Path(settings.BASE_DIR) / raw.object_uri).unlink(missing_ok=True)


def _dash_box_stats(result: InspInferenceResult) -> dict:
    """박스 확신도 최저 · 평균 (박스 0개면 둘 다 None) — 검사 마트 · 이미지 상세가 같이 씀 (RF51)"""
    return result.boxes.aggregate(min=Min("confidence"), avg=Avg("confidence"))


def _dash_label_stats(attempt: InspInferenceAttempt) -> list[dict]:
    """
    상세 결과(박스)를 클래스별로 묶은 통계
    → [{"label", "box_count", "max_confidence", "min_confidence", "avg_confidence"}, ...]
    - 박스 많은 순 (같으면 이름순) / 실패했거나 박스 0개면 빈 리스트
    """
    result = getattr(attempt, "result", None)
    if result is None:
        return []

    return list(
        result.boxes.values("label")
        .annotate(
            box_count=Count("id"),
            max_confidence=Max("confidence"),
            min_confidence=Min("confidence"),
            avg_confidence=Avg("confidence"),
        )
        .order_by("-box_count", "label")
    )


def dash_build_mart(attempt: InspInferenceAttempt) -> DashInspectionMart:
    """
    [마트 만들기] 추론 시도 1건 → 검사 마트 1줄

    - 여러 테이블(추론 시도 · User · InspDevice · AI · 추론 결과 · 상세 결과)의 값을
    한 줄로 펼쳐서 저장합니다.
    - 같은 시도로 다시 부르면 새로 만들지 않고 덮어씁니다. (update_or_create)
    - 실패한 시도는 결과 쪽 컬럼이 전부 NULL, 박스 0개면 확신도 3개가 NULL 입니다.
    """

    # 추론 결과 (실패한 시도에는 없음)
    result = getattr(attempt, "result", None)

    min_confidence = avg_confidence = None
    if result is not None:
        stats = _dash_box_stats(result)
        min_confidence = stats["min"]
        avg_confidence = stats["avg"]          # 박스 전체 평균 (박스 0개면 None)

    mart, _ = DashInspectionMart.objects.update_or_create(
        attempt=attempt,
        defaults={
            "requested_at": attempt.requested_at,
            "username": attempt.user.username,
            "device_code": attempt.device.code,
            "is_device_on": attempt.is_device_on,    # InspDevice(지금 상태)가 아니라 추론 시도(검사 당시)에서 복사
            "model_key": attempt.ai_model.model_key,
            "status": attempt.status,
            "error_message": attempt.error_message,
            "decision": result.decision if result else None,
            "max_confidence": result.confidence if result else None,
            "min_confidence": min_confidence,
            "avg_confidence": avg_confidence,
            "box_count": result.box_count if result else None,
            "inference_ms": result.inference_ms if result else None,
        },
    )
    return mart


def dash_build_class_mart(attempt: InspInferenceAttempt) -> list[DashClassMart]:
    """
    [클래스별 마트 만들기] 추론 시도 1건 → 클래스 종류 수만큼 N줄

    - 다시 부르면 그 시도의 줄을 지우고 새로 만듭니다. (덮어쓰기)
    - 실패했거나 박스가 0개면 줄을 만들지 않습니다.
    """
    DashClassMart.objects.filter(attempt=attempt).delete()

    rows = [
        DashClassMart(
            attempt=attempt,
            requested_at=attempt.requested_at,
            username=attempt.user.username,
            **stat,     # label, box_count, max/min/avg_confidence
        )
        for stat in _dash_label_stats(attempt)
    ]
    return DashClassMart.objects.bulk_create(rows)


# ─────────────────────────────────────────────
# 조회 (이미지 목록 · 상세 · 기간 분석)
# ─────────────────────────────────────────────
def _dash_period_range(date_from, date_to):
    """
    한국시간 날짜 → 실제 비교할 시각 범위 [시작, 끝)
    - from 2026-12-04 → 2026-12-04 00:00 부터
    - to   2026-12-04 → 2026-12-05 00:00 전까지 (= 12-04 하루 전체 포함)
    """
    tz = timezone.get_current_timezone()   # settings.TIME_ZONE = Asia/Seoul
    start = timezone.make_aware(datetime.combine(date_from, time.min), tz) if date_from else None
    end = timezone.make_aware(datetime.combine(date_to + timedelta(days=1), time.min), tz) if date_to else None
    return start, end


def dash_list_images(*, user, date_from, date_to):
    """
    [이미지 목록] 추론 시도 (실패 포함, 최신순)
    - user 가 None 이면 전체 회원
    """
    attempts = InspInferenceAttempt.objects.select_related("user", "device", "result").order_by("-requested_at", "-id")

    if user is not None:
        attempts = attempts.filter(user=user)

    start, end = _dash_period_range(date_from, date_to)
    if start:
        attempts = attempts.filter(requested_at__gte=start)
    if end:
        attempts = attempts.filter(requested_at__lt=end)

    return attempts


def dash_get_image_detail(attempt_id):
    """
    [이미지 1장] 추론 시도 + 회원 · 장치 · 모델 · 결과 · 박스 · 원본을 한 번에 (없으면 None)
    """
    return (
        InspInferenceAttempt.objects
        .select_related("user", "device", "ai_model", "result", "raw")
        .prefetch_related("result__boxes")
        .filter(pk=attempt_id)
        .first()
    )


def _dash_round4(value):
    return None if value is None else round(value, 4)


def dash_get_image_stats(result: InspInferenceResult) -> dict:
    """
    [이미지 1장 지표] 03 · 4_KPI 4장 · 검사 마트 · 클래스별 마트와 같은 계산
    → {"max_confidence", "min_confidence", "avg_confidence", "classes": [{label, box_count, avg/max/min_confidence}, ...]}
    - 확신도는 모두 소수 넷째 자리 (최고는 추론 결과 confidence 를 반올림 · RF40)
    - 박스 0개면 확신도 None, classes 빈 목록
    """
    stats = _dash_box_stats(result)
    classes = [
        {
            "label": row["label"],
            "box_count": row["box_count"],
            "avg_confidence": _dash_round4(row["avg_confidence"]),
            "max_confidence": _dash_round4(row["max_confidence"]),
            "min_confidence": _dash_round4(row["min_confidence"]),
        }
        for row in _dash_label_stats(result.attempt)
    ]
    return {
        "max_confidence": _dash_round4(result.confidence),
        "min_confidence": _dash_round4(stats["min"]),
        "avg_confidence": _dash_round4(stats["avg"]),
        "classes": classes,
    }


def dash_get_image_file(attempt: InspInferenceAttempt):
    """
    [원본 이미지 파일] → (파일 경로, Content-Type) · 원본 기록이나 파일이 없으면 (None, None)
    - media/ 폴더 밖을 가리키면 열지 않음
    """
    raw = getattr(attempt, "raw", None)
    if raw is None:
        return None, None

    path = (Path(settings.BASE_DIR) / raw.object_uri).resolve()
    if not path.is_relative_to(Path(settings.MEDIA_ROOT).resolve()) or not path.is_file():
        return None, None

    content_type = (
        raw.raw_payload.get("content_type")
        or mimetypes.guess_type(path.name)[0]
        or "application/octet-stream"
    )
    return path, content_type


# ─────────────────────────────────────────────
# 기간 분석 (Gold : 마트 2개를 조회할 때 집계 · 03 · 4_KPI 1 · 2장)
# ─────────────────────────────────────────────
def _dash_rate(part, whole):
    """비율 % (소수 둘째 자리) · 분모가 0 이면 None (화면은 N/A)"""
    return round(part / whole * 100, 2) if whole else None


def _dash_in_period(queryset, *, user, date_from, date_to):
    """마트를 회원 · 기간으로 거르기 (마트에는 회원 번호 대신 username 이 있음)"""
    if user is not None:
        queryset = queryset.filter(username=user.username)

    start, end = _dash_period_range(date_from, date_to)
    if start:
        queryset = queryset.filter(requested_at__gte=start)
    if end:
        queryset = queryset.filter(requested_at__lt=end)
    return queryset


def dash_get_summary(*, user, date_from, date_to) -> dict:
    """
    [기간 분석] F-13 · F-14 · F-15 → 04 API-5-4 응답 그대로
    - 검사 단위 = 검사 마트, 클래스 단위 = 클래스별 마트 (운영 테이블은 읽지 않음)
    - 확신도 평균은 박스 수로 가중 (평균끼리 다시 평균내지 않음)
    """
    marts = _dash_in_period(DashInspectionMart.objects.all(), user=user, date_from=date_from, date_to=date_to)
    weighted = Sum(F("avg_confidence") * F("box_count"), output_field=FloatField())   # Σ(평균 × 박스 수)

    # 1️⃣ 검사 현황 · 비율 (F-13 · F-14)
    agg = marts.aggregate(
        total=Count("id"),
        success=Count("id", filter=Q(status="SUCCESS")),
        ok=Count("id", filter=Q(decision="OK")),
        ng=Count("id", filter=Q(decision="NG")),
        failed=Count("id", filter=Q(status="FAILED")),
        failed_device_off=Count("id", filter=Q(status="FAILED", is_device_on=False)),
        failed_ai_server=Count("id", filter=Q(status="FAILED", is_device_on=True)),
        boxes=Sum("box_count"),            # 이름을 컬럼과 다르게 (같으면 Django 오류)
        confidence_sum=weighted,
        avg_inference_ms=Avg("inference_ms"),
    )
    box_count = agg["boxes"] or 0

    # 2️⃣ 일별 추이 (한국시간 날짜, 검사가 있는 날만)
    daily = (
        marts.annotate(day=TruncDate("requested_at", tzinfo=timezone.get_current_timezone()))
        .values("day")
        .annotate(
            total=Count("id"),
            ok=Count("id", filter=Q(decision="OK")),
            ng=Count("id", filter=Q(decision="NG")),
            failed=Count("id", filter=Q(status="FAILED")),
        )
        .order_by("day")
    )

    # 3️⃣ 클래스별 (F-15)
    classes = (
        _dash_in_period(DashClassMart.objects.all(), user=user, date_from=date_from, date_to=date_to)
        .values("label")
        .annotate(
            boxes=Sum("box_count"),
            confidence_sum=weighted,
            max_conf=Max("max_confidence"),
            min_conf=Min("min_confidence"),
        )
        .order_by("-boxes", "label")
    )

    return {
        "from": date_from.isoformat() if date_from else None,
        "to": date_to.isoformat() if date_to else None,
        "user": {"id": user.pk, "username": user.username} if user is not None else "all",
        "inspection": {
            "total": agg["total"],
            "success": agg["success"],
            "ok": agg["ok"],
            "ng": agg["ng"],
            "failed": agg["failed"],
            "failed_device_off": agg["failed_device_off"],
            "failed_ai_server": agg["failed_ai_server"],
            "box_count": box_count,
        },
        "rates": {
            "ng_rate": _dash_rate(agg["ng"], agg["ok"] + agg["ng"]),
            "failed_rate": _dash_rate(agg["failed"], agg["total"]),
            "avg_confidence": _dash_round4(agg["confidence_sum"] / box_count) if box_count else None,
            "avg_inference_ms": round(agg["avg_inference_ms"], 1) if agg["avg_inference_ms"] is not None else None,
        },
        "daily": [
            {"date": row["day"].isoformat(), "total": row["total"], "ok": row["ok"], "ng": row["ng"], "failed": row["failed"]}
            for row in daily
        ],
        "classes": [
            {
                "label": row["label"],
                "box_count": row["boxes"],
                "avg_confidence": _dash_round4(row["confidence_sum"] / row["boxes"]),
                "max_confidence": _dash_round4(row["max_conf"]),
                "min_confidence": _dash_round4(row["min_conf"]),
            }
            for row in classes
        ],
    }