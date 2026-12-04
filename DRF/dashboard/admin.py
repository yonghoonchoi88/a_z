from django.contrib import admin

from .models import ClassMart, InspectionMart, LakehouseRaw


@admin.register(LakehouseRaw)
class LakehouseRawAdmin(admin.ModelAdmin):
    list_display = ("id", "attempt", "object_uri", "file_sha256")


@admin.register(InspectionMart)
class InspectionMartAdmin(admin.ModelAdmin):
    list_display = (
        "id", "attempt", "requested_at", "username", "device_code", "is_device_on",
        "model_key", "status", "decision", "box_count", "top_label",
    )
    list_filter = ("status", "decision", "is_device_on", "device_code", "model_key")


@admin.register(ClassMart)
class ClassMartAdmin(admin.ModelAdmin):
    list_display = (
        "id", "attempt", "requested_at", "username", "label",
        "box_count", "max_confidence", "min_confidence", "avg_confidence",
    )
    list_filter = ("label",)