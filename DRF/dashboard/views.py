from django.http import FileResponse
from django.shortcuts import render
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .paginations import DashImagePagination
from .serializers import OTHER_USER_MESSAGE, DashImageDetailSerializer, DashImageListSerializer, DashRecordQuerySerializer
from .services import dash_get_image_detail, dash_get_image_file, dash_get_summary, dash_list_images


@ensure_csrf_cookie
def dash_page(request):
    """
    [검사 기록 · 분석 화면] SCR-002 (02 화면설계서 3장)
    GET /dashboard/

    - Page View : 화면(HTML)만 내려줌 → 데이터는 dashboard.js 가 조회 API 로 가져옴
    - 로그인 확인도 화면(JS)이 토큰으로 함 (insp_main_page 와 같은 방식)
    """
    return render(request, "dashboard/dashboard.html")

def _dash_get_visible_image(request, attempt_id, not_found_message):
    """
    볼 수 있는 검사 1건 찾기 (본인 데이터 제한 · JWT STEP 08)
    - 없으면 404 · 일반 사용자가 남의 검사를 열면 403 (관리자는 모두 볼 수 있음)
    """
    attempt = dash_get_image_detail(attempt_id)
    if attempt is None:
        raise NotFound(not_found_message)
    if not request.user.is_staff and attempt.user.pk != request.user.pk:
        raise PermissionDenied(OTHER_USER_MESSAGE)
    return attempt


class DashImageListView(APIView):
    """
    [이미지 목록] F-09 · F-21
    GET /dashboard/api/images/?from=YYYY-MM-DD&to=YYYY-MM-DD&user=<회원 번호 | all>&page=1&page_size=15

    - 로그인 후 사용 가능 (JWT · IsAuthenticated) · 실패한 검사도 포함 · 최신순
    - 조회 조건 검사(400 · 403)는 DashRecordQuerySerializer, 조회는 services.dash_list_images
    (일반 사용자는 본인 것만 · 남의 번호나 all 은 403)
    - 한 페이지 15건 (paginations.py) · count 는 전체 건수 · 없는 페이지는 404
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        query = DashRecordQuerySerializer(data=request.query_params, context={"request": request})
        query.is_valid(raise_exception=True)

        attempts = dash_list_images(**query.validated_data)

        paginator = DashImagePagination()
        page = paginator.paginate_queryset(attempts, request, view=self)
        results = DashImageListSerializer(page, many=True).data

        return paginator.get_paginated_response(results)


class DashImageDetailView(APIView):
    """
    [이미지 1장 상세] F-10
    GET /dashboard/api/images/<attempt_id>/

    - 본인 또는 관리자만 (남의 검사 403, 없는 번호 404)
    - 실패한 검사는 result 가 null (원본 이미지 file_url 은 있음)
    """

    permission_classes = [IsAuthenticated]

    def get(self, request, attempt_id):
        attempt = _dash_get_visible_image(request, attempt_id, "검사 기록을 찾을 수 없습니다.")
        return Response(DashImageDetailSerializer(attempt).data)


class DashImageFileView(APIView):
    """
    [원본 이미지 파일] F-10 · F-22
    GET /dashboard/api/images/<attempt_id>/file/

    - 본인 또는 관리자만 · 공개 주소(/media/) 대신 이 API 로만 원본을 받음
    - 응답은 JSON 이 아니라 이미지 바이트
    """

    permission_classes = [IsAuthenticated]

    def get(self, request, attempt_id):
        attempt = _dash_get_visible_image(request, attempt_id, "원본 이미지를 찾을 수 없습니다.")

        path, content_type = dash_get_image_file(attempt)
        if path is None:
            raise NotFound("원본 이미지를 찾을 수 없습니다.")

        return FileResponse(open(path, "rb"), content_type=content_type)


class DashSummaryView(APIView):
    """
    [기간 분석] F-13 · F-14 · F-15 · F-21
    GET /dashboard/api/summary/?from=YYYY-MM-DD&to=YYYY-MM-DD&user=<회원 번호 | all>

    - 조회 조건은 이미지 목록과 같음 (DashRecordQuerySerializer)
    - 마트 2개만 읽어서 집계 (services.dash_get_summary · 계산식은 05 KPI정의서)
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        query = DashRecordQuerySerializer(data=request.query_params, context={"request": request})
        query.is_valid(raise_exception=True)

        return Response(dash_get_summary(**query.validated_data))