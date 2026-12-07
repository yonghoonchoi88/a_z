from django.urls import path
from . import views

urlpatterns = [
    path("api/signup/", views.SignupView.as_view(), name="signup-api"),   # POST 회원가입
    path("api/login/", views.login_api, name="login-api"),      # POST 로그인
    path("api/logout/", views.logout_api, name="logout-api"),   # POST 로그아웃
    path("api/me/", views.me_api, name="me-api"),               # GET  로그인 상태 확인
    path("api/users/", views.user_list_api, name="user-list-api"),  # GET  회원 목록 (관리자)
]