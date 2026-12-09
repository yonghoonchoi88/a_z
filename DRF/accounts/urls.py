from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView   # 라이브러리: 로그인 확인 + JWT 발급, 재발급
from . import views

urlpatterns = [
    path("api/signup/", views.AccSignupView.as_view(), name="signup-api"),                 # POST 회원가입
    path("api/token/", TokenObtainPairView.as_view(), name="token-obtain-api"),         # POST JWT 로그인 → access · refresh
    path("api/token/refresh/", TokenRefreshView.as_view(), name="token-refresh-api"),   # POST refresh → 새 access (STEP 09)
    path("api/me/", views.AccMeView.as_view(), name="me-api"),                             # GET  내 정보 · 로그인 상태 확인 (JWT)
    path("api/users/", views.AccUserListView.as_view(), name="user-list-api"),             # GET  회원 목록 (관리자)
]