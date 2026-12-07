from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView   # 라이브러리: 로그인 확인 + JWT 발급
from . import views

urlpatterns = [
    path("api/signup/", views.SignupView.as_view(), name="signup-api"),           # POST 회원가입
    path("api/login/", views.login_api, name="login-api"),                        # POST 로그인 (세션 · STEP 10 에서 정리)
    path("api/token/", TokenObtainPairView.as_view(), name="token-obtain-api"),   # POST JWT 로그인 → access · refresh
    path("api/logout/", views.logout_api, name="logout-api"),                     # POST 로그아웃
    path("api/me/", views.MeView.as_view(), name="me-api"),                       # GET  내 정보 · 로그인 상태 확인 (JWT)
    path("api/users/", views.UserListView.as_view(), name="user-list-api"),                # GET  회원 목록 (관리자)
]