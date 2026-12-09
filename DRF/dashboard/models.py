from django.db import models

from inspections.models import InspInferenceAttempt


# ─────────────────────────────────────────────
# 데이터 레이어 (원본 · 마트)
# - 검사 기록(inspections)의 추론 시도 1건에 1:1 로 붙습니다.
# ─────────────────────────────────────────────
class DashLakehouseRaw(models.Model):
    """
    [레이크하우스 원본] 업로드된 원본 1장당 1줄
    - 이미지 자체는 파일로 두고, DB에는 위치(object_uri)만 저장합니다.
    - raw_payload : 업로드 요청 정보(파일명, 크기, 형식 등) 그대로
    """

    attempt = models.OneToOneField(
        InspInferenceAttempt,
        on_delete=models.CASCADE,
        related_name="raw",
        verbose_name="추론 시도",
    )
    object_uri = models.CharField("원본 저장 위치", max_length=500)
    file_sha256 = models.CharField("원본 해시", max_length=64, db_index=True)
    raw_payload = models.JSONField("업로드 요청 정보")

    class Meta:
        db_table = "dash_lakehouse_raw"
        verbose_name = "레이크하우스 원본"
        verbose_name_plural = "레이크하우스 원본"

    attempt_id: int  # attempt 의 실제 컬럼 (Django 가 자동 생성, 편집기 타입 표시용)

    def __str__(self):
        return f"원본 #{self.pk} (시도 #{self.attempt_id})"


class DashInspectionMart(models.Model):
    """
    [검사 마트] 검사 요청 1회당 1줄 (실패 포함)
    - 통계 화면용으로 여러 테이블 값을 한 줄에 펼쳐 둔 테이블
    - 결과 쪽 컬럼은 실패했거나(전부) 박스가 0개일 때(확신도 3개) NULL
    - device_type · conf_threshold · top_label 은 v1.9 에서 삭제: 저장만 하고 화면 · API · KPI 어디서도 읽지 않았음 (03 · 6_DataMart)
    """

    attempt = models.OneToOneField(
        InspInferenceAttempt,
        on_delete=models.CASCADE,
        related_name="mart",
        verbose_name="추론 시도",
    )
    requested_at = models.DateTimeField("요청 날짜, 시간", db_index=True)               # ← 추론 시도
    username = models.CharField("요청자 ID", max_length=150)                           # ← User
    device_code = models.CharField("디바이스 코드", max_length=50)                      # ← InspDevice
    is_device_on = models.BooleanField("디바이스 작동 여부 (검사 당시)", default=True)    # ← 추론 시도
    model_key = models.CharField("모델 키", max_length=100)                            # ← AI
    status = models.CharField("성공/실패", max_length=10)                               # ← 추론 시도
    error_message = models.TextField("실패 이유", null=True, blank=True)                # ← 추론 시도
    decision = models.CharField("판정 (OK/NG)", max_length=2, null=True, blank=True)   # ← 추론 결과
    max_confidence = models.FloatField("최고 확신도", null=True, blank=True)            # ← 추론 결과
    min_confidence = models.FloatField("최저 확신도", null=True, blank=True)            # ← 상세 결과
    avg_confidence = models.FloatField("평균 확신도", null=True, blank=True)            # ← 상세 결과
    box_count = models.PositiveIntegerField("박스 개수", null=True, blank=True)         # ← 추론 결과
    inference_ms = models.FloatField("추론 걸린 시간 (ms)", null=True, blank=True)       # ← 추론 결과
    

    class Meta:
        db_table = "dash_inspection_mart"
        verbose_name = "검사 마트"
        verbose_name_plural = "검사 마트"
        ordering = ["-requested_at"]

    attempt_id: int  # attempt 의 실제 컬럼 (Django 가 자동 생성, 편집기 타입 표시용)
    
    def __str__(self):
        return f"마트 #{self.pk} (시도 #{self.attempt_id})"



class DashClassMart(models.Model):
    """
    [클래스별 마트] 검사 1회 × 클래스 1종당 1줄
    - 상세 결과(박스)를 클래스별로 묶어 개수 · 확신도(최고/최저/평균)를 미리 계산해 둔 테이블
    - 박스가 있는 클래스만 줄이 생깁니다. (실패했거나 박스 0개면 줄 없음 → 전부 NOT NULL)
    """

    attempt = models.ForeignKey(
        InspInferenceAttempt,
        on_delete=models.CASCADE,
        related_name="class_marts",
        verbose_name="추론 시도",
    )
    requested_at = models.DateTimeField("요청 날짜, 시간", db_index=True)   # ← 추론 시도
    username = models.CharField("요청자 ID", max_length=150)               # ← User
    # ← 상세 결과
    label = models.CharField("레이블명", max_length=50)
    box_count = models.PositiveIntegerField("박스 개수")
    max_confidence = models.FloatField("최고 확신도")
    min_confidence = models.FloatField("최저 확신도")
    avg_confidence = models.FloatField("평균 확신도")

    class Meta:
        db_table = "dash_class_mart"
        verbose_name = "클래스별 마트"
        verbose_name_plural = "클래스별 마트"
        ordering = ["-requested_at", "label"]
        constraints = [
            # 같은 검사에 같은 클래스는 1줄만
            models.UniqueConstraint(fields=["attempt", "label"], name="class_mart_unique_attempt_label"),
        ]

    attempt_id: int  # attempt 의 실제 컬럼 (Django 가 자동 생성, 편집기 타입 표시용)

    def __str__(self):
        return f"클래스 마트 #{self.pk} (시도 #{self.attempt_id}, {self.label})"