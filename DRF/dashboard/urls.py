from django.urls import path
from . import views

urlpatterns = [
    # GET /dashboard/api/images/ → 이미지 목록
    path("api/images/", views.image_list_api, name="image-list-api"),

    # GET /dashboard/api/images/<attempt_id>/ → 이미지 1장 상세
    path("api/images/<int:attempt_id>/", views.image_detail_api, name="image-detail-api"),

    # GET /dashboard/api/images/<attempt_id>/file/ → 원본 이미지 파일
    path("api/images/<int:attempt_id>/file/", views.image_file_api, name="image-file-api"),

    # GET /dashboard/api/summary/ → 기간 분석
    path("api/summary/", views.summary_api, name="summary-api"),
]