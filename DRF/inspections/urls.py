from django.urls import path
from . import views

urlpatterns = [
    # GET / → 메인 화면 (= 검사 화면)
    path("", views.insp_page, name="insp_page"),

    # POST /insp/api/inference/ → AI 추론
    path("insp/api/inference/", views.InspInferenceView.as_view(), name="insp_inference_api"),

    # GET /insp/api/devices/ → 장치 목록 (드롭다운)
    path("insp/api/devices/", views.InspDeviceListView.as_view(), name="insp_device_list_api"),

    # PATCH /insp/api/devices/<code>/ → 장치 켜기 / 끄기 (관리자만)
    path("insp/api/devices/<str:code>/", views.InspDeviceStateView.as_view(), name="insp_device_state_api"),
]