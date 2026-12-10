"""
관리자 화면(/admin/) 설정 — 모든 앱의 관리자 권한을 이 파일 한 곳에서 정함
- 일반 사용자 : 관리자 화면에 못 들어옴 (로그인 화면으로 돌려보냄)
- 관리자(is_staff) : 회원 관리(관리자 ↔ 일반 바꾸기), 장치 · AI 모델 추가 · 수정,
  기록(추론 시도 · 결과 · 원본 · 마트) 보기만 → API 의 "관리자" 기준(is_staff)과 같음
- 다른 앱의 admin.py 는 비워 둠. 메뉴는 지금처럼 앱(Accounts · Inspections · Dashboard)별로 나뉘어 보임
"""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from dashboard.models import DashClassMart, DashInspectionMart, DashLakehouseRaw
from inspections.models import InspAIModel, InspDetectionBox, InspDevice, InspInferenceAttempt, InspInferenceResult

from .models import User


def _acc_is_manager(request) -> bool:
    """관리자(is_staff) 인가"""
    return request.user.is_active and request.user.is_staff


# ---------- 권한 틀 2개 ----------
class AccStaffAdmin(admin.ModelAdmin):
    """[편집 가능] 관리자(is_staff)면 보기 · 추가 · 수정 · 삭제"""

    def has_module_permission(self, request):
        return _acc_is_manager(request)

    def has_view_permission(self, request, obj=None):
        return _acc_is_manager(request)

    def has_add_permission(self, request):
        return _acc_is_manager(request)

    def has_change_permission(self, request, obj=None):
        return _acc_is_manager(request)

    def has_delete_permission(self, request, obj=None):
        return _acc_is_manager(request)


class AccReadOnlyAdmin(AccStaffAdmin):
    """
    [보기 전용] 프로그램이 만든 기록(추론 시도 · 결과 · 원본 · 마트)은 관리자도 보기만
    - 손으로 고치거나 지우면 원본 ↔ 마트 값이 어긋나 검증(V1 ~ V10)이 깨짐
    """

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


# ---------- 회원: 관리자 · 일반 사용자 구분 ----------
@admin.register(User)
class AccUserAdmin(AccStaffAdmin, UserAdmin):
    """
    회원 관리 — 관리자(is_staff)
    - 회원 상세 화면 [권한] 칸: "스태프 상태"(is_staff) 체크 = 관리자, 해제 = 일반 사용자
    - 권한 칸에는 관리자 여부 · 활성 여부만 보임 (두 단계만 쓰므로 Django 의 최상위 관리자 · 그룹 · 세부 권한 칸은 숨김)
    - 검사 기록이 있는 회원은 삭제 안 됨 (추론 시도 → 회원 PROTECT). 그만둔 회원은 "활성"을 해제
    - 이미 있는 회원의 아이디는 읽기 전용 (마트가 아이디를 복사해 두고 기간 분석도 아이디로 거름 · 07 4장 · RF22)
      새 회원 추가 화면에서는 아이디를 입력함
    """
    list_display = ("id", "username", "is_staff", "is_active", "date_joined", "last_login")
    list_filter = ("is_staff", "is_active")
    fieldsets = (
        (None, {"fields": ("username", "password")}),
        ("권한", {"fields": ("is_staff", "is_active")}),
        ("날짜", {"fields": ("date_joined", "last_login")}),
    )

    def get_readonly_fields(self, request, obj=None):
        readonly = super().get_readonly_fields(request, obj)
        if obj is not None:   # 회원 변경 화면 (추가 화면은 obj 가 None)
            return (*readonly, "username")
        return readonly


# ---------- inspections: 기준 정보 (편집 가능) ----------
@admin.register(InspDevice)
class AccDeviceAdmin(AccStaffAdmin):
    list_display = ("id", "code", "name", "type", "is_device_on", "created_at")
    list_editable = ("is_device_on",)   # 목록에서 바로 켜고 끄기


@admin.register(InspAIModel)
class AccAIModelAdmin(AccStaffAdmin):
    list_display = ("id", "model_key", "name", "created_at")


# ---------- inspections: 검사 기록 (보기 전용) ----------
@admin.register(InspInferenceAttempt)
class AccInferenceAttemptAdmin(AccReadOnlyAdmin):
    list_display = ("id", "user", "device", "is_device_on", "ai_model", "file_name", "status", "requested_at")
    list_filter = ("status", "is_device_on", "device", "ai_model")


class AccDetectionBoxInline(admin.TabularInline):
    """결과 화면 안의 박스 표도 보기만"""
    model = InspDetectionBox
    extra = 0

    def has_view_permission(self, request, obj=None):
        return _acc_is_manager(request)

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(InspInferenceResult)
class AccInferenceResultAdmin(AccReadOnlyAdmin):
    list_display = ("id", "attempt", "decision", "confidence", "box_count", "inference_ms")
    list_filter = ("decision",)
    inlines = [AccDetectionBoxInline]


# ---------- dashboard: 원본 · 마트 (보기 전용) ----------
@admin.register(DashLakehouseRaw)
class AccLakehouseRawAdmin(AccReadOnlyAdmin):
    list_display = ("id", "attempt", "object_uri", "file_sha256")


@admin.register(DashInspectionMart)
class AccInspectionMartAdmin(AccReadOnlyAdmin):
    list_display = (
        "id", "attempt", "requested_at", "username", "device_code", "is_device_on",
        "model_key", "status", "decision", "box_count",
    )
    list_filter = ("status", "decision", "is_device_on", "device_code", "model_key")


@admin.register(DashClassMart)
class AccClassMartAdmin(AccReadOnlyAdmin):
    list_display = (
        "id", "attempt", "requested_at", "username", "label",
        "box_count", "max_confidence", "min_confidence", "avg_confidence",
    )
    list_filter = ("label",)
