from django.urls import path
from . import views

urlpatterns = [
    # GET /dashboard/api/images/ → 이미지 목록
    path("api/images/", views.image_list_api, name="image-list-api"),
]