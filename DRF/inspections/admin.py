from django.contrib import admin

from .models import AIModel, DetectionBox, Device, InferenceAttempt, InferenceResult


@admin.register(Device)
class DeviceAdmin(admin.ModelAdmin):
    list_display = ("id", "code", "name", "type", "is_device_on", "created_at")
    list_editable = ("is_device_on",)   # 목록에서 바로 켜고 끄기


@admin.register(AIModel)
class AIModelAdmin(admin.ModelAdmin):
    list_display = ("id", "model_key", "name", "imgsz", "conf", "created_at")


@admin.register(InferenceAttempt)
class InferenceAttemptAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "device", "is_device_on", "ai_model", "file_name", "status", "requested_at")
    list_filter = ("status", "is_device_on", "device", "ai_model")


class DetectionBoxInline(admin.TabularInline):
    model = DetectionBox
    extra = 0


@admin.register(InferenceResult)
class InferenceResultAdmin(admin.ModelAdmin):
    list_display = ("id", "attempt", "decision", "confidence", "box_count", "inference_ms")
    list_filter = ("decision",)
    inlines = [DetectionBoxInline]