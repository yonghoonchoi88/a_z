from django.urls import path
from . import views

urlpatterns = [
    # GET / → 메인 화면 (= 검사 화면)
    path("", views.main_page, name="main-page"),

    # POST /inspections/api/inference/ → AI 추론
    path("inspections/api/inference/", views.inference_api, name="inference-api"),
]