from django.urls import path
from . import views

urlpatterns = [
    # GET /dashboard/ → 검사 기록 · 분석 화면 (SCR-002)
    path("", views.dash_page, name="dashboard-page"),

    # GET /dashboard/api/images/ → 이미지 목록
    path("api/images/", views.DashImageListView.as_view(), name="image-list-api"),

    # GET /dashboard/api/images/<attempt_id>/ → 이미지 1장 상세
    path("api/images/<int:attempt_id>/", views.DashImageDetailView.as_view(), name="image-detail-api"),

    # GET /dashboard/api/images/<attempt_id>/file/ → 원본 이미지 파일
    path("api/images/<int:attempt_id>/file/", views.DashImageFileView.as_view(), name="image-file-api"),

    # GET /dashboard/api/summary/ → 기간 분석
    path("api/summary/", views.DashSummaryView.as_view(), name="summary-api"),
]