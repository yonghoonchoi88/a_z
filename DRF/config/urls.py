from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('', include('inspections.urls')),          # 메인 화면(/) + 검사 API(/inspections/api/...)
    path('admin/', admin.site.urls),
    path('accounts/', include('accounts.urls')),    # 회원가입 / 로그인
    path('dashboard/', include('dashboard.urls')),  # 이미지 조회 / 기간 분석
]