from django.shortcuts import render
from django.views.decorators.csrf import ensure_csrf_cookie


@ensure_csrf_cookie
def main_page(request):
    """
    [메인 화면] 엄마 페이지
    GET /

    - 피그마 Desktop - 1 화면을 보여줍니다.
    - ensure_csrf_cookie : 화면이 열릴 때 csrftoken 쿠키를 브라우저에 심어줍니다.
    → JS(api.js)가 POST 요청할 때 이 값을 X-CSRFToken 헤더로 보냅니다.
    """
    return render(request, "mainpage/main.html")