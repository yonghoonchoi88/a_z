from django.db.models import Avg, Count, Max, Min

from inspections.models import InferenceAttempt

from .models import ClassMart, InspectionMart


def _label_stats(attempt: InferenceAttempt) -> list[dict]:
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


def build_mart(attempt: InferenceAttempt) -> InspectionMart:
    """
    [마트 만들기] 추론 시도 1건 → 검사 마트 1줄

    - 여러 테이블(추론 시도 · User · Device · AI · 추론 결과 · 상세 결과)의 값을
      한 줄로 펼쳐서 저장합니다.
    - 같은 시도로 다시 부르면 새로 만들지 않고 덮어씁니다. (update_or_create)
    - 실패한 시도는 결과 쪽 컬럼이 전부 NULL, 박스 0개면 확신도 3개 · top_label 이 NULL 입니다.
    """

    # 추론 결과 (실패한 시도에는 없음)
    result = getattr(attempt, "result", None)

    min_confidence = avg_confidence = top_label = None
    if result is not None:
        stats = result.boxes.aggregate(min=Min("confidence"), avg=Avg("confidence"))
        min_confidence = stats["min"]
        avg_confidence = stats["avg"]          # 박스 전체 평균 (박스 0개면 None)
        labels = _label_stats(attempt)
        top_label = labels[0]["label"] if labels else None

    mart, _ = InspectionMart.objects.update_or_create(
        attempt=attempt,
        defaults={
            "requested_at": attempt.requested_at,
            "username": attempt.user.username,
            "device_code": attempt.device.code,
            "device_type": attempt.device.type,
            "is_device_on": attempt.is_device_on,    # Device(지금 상태)가 아니라 추론 시도(검사 당시)에서 복사
            "model_key": attempt.ai_model.model_key,
            "conf_threshold": attempt.ai_model.conf,
            "status": attempt.status,
            "error_message": attempt.error_message,
            "decision": result.decision if result else None,
            "max_confidence": result.confidence if result else None,
            "min_confidence": min_confidence,
            "avg_confidence": avg_confidence,
            "box_count": result.box_count if result else None,
            "inference_ms": result.inference_ms if result else None,
            "top_label": top_label,
        },
    )
    return mart


def build_class_mart(attempt: InferenceAttempt) -> list[ClassMart]:
    """
    [클래스별 마트 만들기] 추론 시도 1건 → 클래스 종류 수만큼 N줄

    - 다시 부르면 그 시도의 줄을 지우고 새로 만듭니다. (덮어쓰기)
    - 실패했거나 박스가 0개면 줄을 만들지 않습니다.
    """
    ClassMart.objects.filter(attempt=attempt).delete()

    rows = [
        ClassMart(
            attempt=attempt,
            requested_at=attempt.requested_at,
            username=attempt.user.username,
            **stat,     # label, box_count, max/min/avg_confidence
        )
        for stat in _label_stats(attempt)
    ]
    return ClassMart.objects.bulk_create(rows)