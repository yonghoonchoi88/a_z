from django.shortcuts import render

# Create your views here.
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .serializers import ImageListSerializer, RecordQuerySerializer
from .services import list_attempts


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