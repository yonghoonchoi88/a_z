from django.urls import path
from . import views

urlpatterns = [
    # GET / → 메인 화면
    path("", views.main_page, name="main-page"),
]