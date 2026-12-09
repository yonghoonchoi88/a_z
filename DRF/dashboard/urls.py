from django.urls import path
from . import views

urlpatterns = [
    # GET /dash/ → 검사 기록 · 분석 화면 (SCR-002)
    path("", views.dash_page, name="dash_page"),

    # GET /dash/api/images/ → 이미지 목록
    path("api/images/", views.DashImageListView.as_view(), name="dash_image_list_api"),

    # GET /dash/api/images/<attempt_id>/ → 이미지 1장 상세
    path("api/images/<int:attempt_id>/", views.DashImageDetailView.as_view(), name="dash_image_detail_api"),

    # GET /dash/api/images/<attempt_id>/file/ → 원본 이미지 파일
    path("api/images/<int:attempt_id>/file/", views.DashImageFileView.as_view(), name="dash_image_file_api"),

    # GET /dash/api/summary/ → 기간 분석
    path("api/summary/", views.DashSummaryView.as_view(), name="dash_summary_api"),
]