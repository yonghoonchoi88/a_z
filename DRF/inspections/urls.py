from django.urls import path
from . import views

urlpatterns = [
    # GET / → 메인 화면 (= 검사 화면)
    path("", views.insp_main_page, name="main-page"),

    # POST /inspections/api/inference/ → AI 추론
    path("inspections/api/inference/", views.InspInferenceView.as_view(), name="inference-api"),

    # GET /inspections/api/devices/ → 장치 목록 (드롭다운)
    path("inspections/api/devices/", views.InspDeviceListView.as_view(), name="device-list-api"),

    # PATCH /inspections/api/devices/<code>/ → 장치 켜기 / 끄기 (관리자만)
    path("inspections/api/devices/<str:code>/", views.InspDeviceStateView.as_view(), name="device-state-api"),
]