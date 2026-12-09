from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('', include('inspections.urls')),          # 메인 화면(/) + 검사 API(/insp/api/...) · 주소 규칙은 07 공통개발규약 9-2
    path('admin/', admin.site.urls),
    path('acc/', include('accounts.urls')),         # 회원가입 · 로그인 · 회원 목록 (/acc/api/...)
    path('dash/', include('dashboard.urls')),        # 검사 기록 · 분석 화면(/dash/) + 조회 API(/dash/api/...)
]