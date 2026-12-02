from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('', include('mainpage.urls')),             # 엄마 페이지 (메인 화면)
    path('admin/', admin.site.urls),
    path('accounts/', include('accounts.urls')),    # 회원가입 / 로그인
    path('kimchi/', include('kimchi.urls')),        
    path('ai_gateway/', include('ai_gateway.urls')),  
]