from django.contrib import admin

from .models import AIModel, DetectionBox, Device, InferenceAttempt, InferenceResult


class ReadOnlyAdmin(admin.ModelAdmin):
    """
    [보기 전용] 프로그램이 만든 기록(추론 시도 · 결과 · 원본 · 마트)은 관리자 화면에서 보기만
    - 손으로 고치거나 지우면 원본 ↔ 마트 값이 어긋나 검증(V1 ~ V10)이 깨짐
    - 장치 · AI 모델 · 회원은 관리자가 관리하는 기준 정보라 지금처럼 편집 가능
    """

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Device)
class DeviceAdmin(admin.ModelAdmin):
    list_display = ("id", "code", "name", "type", "is_device_on", "created_at")
    list_editable = ("is_device_on",)   # 목록에서 바로 켜고 끄기


@admin.register(AIModel)
class AIModelAdmin(admin.ModelAdmin):
    list_display = ("id", "model_key", "name", "imgsz", "conf", "created_at")


@admin.register(InferenceAttempt)
class InferenceAttemptAdmin(ReadOnlyAdmin):
    list_display = ("id", "user", "device", "is_device_on", "ai_model", "file_name", "status", "requested_at")
    list_filter = ("status", "is_device_on", "device", "ai_model")


class DetectionBoxInline(admin.TabularInline):
    model = DetectionBox
    extra = 0

    # 결과 화면 안의 박스 표도 보기만
    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(InferenceResult)
class InferenceResultAdmin(ReadOnlyAdmin):
    list_display = ("id", "attempt", "decision", "confidence", "box_count", "inference_ms")
    list_filter = ("decision",)
    inlines = [DetectionBoxInline]