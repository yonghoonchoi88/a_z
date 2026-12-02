from django.urls import path
from . import views

urlpatterns = [
    # POST /ai_gateway/api/inference/ → AI 추론
    path("api/inference/", views.inference_api, name="inference-api"),
]