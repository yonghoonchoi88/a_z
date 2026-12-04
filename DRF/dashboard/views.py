from django.http import FileResponse
from rest_framework.decorators import api_view, permission_classes
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .serializers import OTHER_USER_MESSAGE, ImageDetailSerializer, ImageListSerializer, RecordQuerySerializer
from .services import get_attempt_detail, list_attempts, raw_file, summarize


def _get_visible_attempt(request, attempt_id, not_found_message):
    """
    볼 수 있는 검사 1건 찾기
    - 없으면 404 · 일반 사용자가 남의 검사를 열면 403 (관리자는 모두 볼 수 있음)
    """
    attempt = get_attempt_detail(attempt_id)
    if attempt is None:
        raise NotFound(not_found_message)
    if not request.user.is_staff and attempt.user.pk != request.user.pk:
        raise PermissionDenied(OTHER_USER_MESSAGE)
    return attempt


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def image_list_api(request):
    """
    [이미지 목록] F-09 · F-21
    GET /dashboard/api/images/?from=YYYY-MM-DD&to=YYYY-MM-DD&user=<회원 번호 | all>

    - 로그인 후 사용 가능 · 실패한 검사도 포함 · 최신순
    - 조회 조건 검사(400 · 403)는 RecordQuerySerializer, 조회는 services.list_attempts
    """
    query = RecordQuerySerializer(data=request.query_params, context={"request": request})
    query.is_valid(raise_exception=True)

    attempts = list_attempts(**query.validated_data)
    results = ImageListSerializer(attempts, many=True).data

    return Response({"count": len(results), "results": results})


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def image_detail_api(request, attempt_id):
    """
    [이미지 1장 상세] F-10
    GET /dashboard/api/images/<attempt_id>/

    - 본인 또는 관리자만 (남의 검사 403, 없는 번호 404)
    - 실패한 검사는 result 가 null (원본 이미지 file_url 은 있음)
    """
    attempt = _get_visible_attempt(request, attempt_id, "검사 기록을 찾을 수 없습니다.")
    return Response(ImageDetailSerializer(attempt).data)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def image_file_api(request, attempt_id):
    """
    [원본 이미지 파일] F-10 · F-22
    GET /dashboard/api/images/<attempt_id>/file/

    - 본인 또는 관리자만 · 공개 주소(/media/) 대신 이 API 로만 원본을 받음
    - 응답은 JSON 이 아니라 이미지 바이트
    """
    attempt = _get_visible_attempt(request, attempt_id, "원본 이미지를 찾을 수 없습니다.")

    path, content_type = raw_file(attempt)
    if path is None:
        raise NotFound("원본 이미지를 찾을 수 없습니다.")

    return FileResponse(open(path, "rb"), content_type=content_type)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def summary_api(request):
    """
    [기간 분석] F-13 · F-14 · F-15 · F-21
    GET /dashboard/api/summary/?from=YYYY-MM-DD&to=YYYY-MM-DD&user=<회원 번호 | all>

    - 조회 조건은 이미지 목록과 같음 (RecordQuerySerializer)
    - 마트 2개만 읽어서 집계 (services.summarize · 계산식은 05 KPI정의서)
    """
    query = RecordQuerySerializer(data=request.query_params, context={"request": request})
    query.is_valid(raise_exception=True)

    return Response(summarize(**query.validated_data))