from rest_framework import status
from rest_framework.decorators import api_view, parser_classes, permission_classes
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .serializers import InferenceRequestSerializer
from .services import AIServerError, analyze_image, load_image   # [수정] AIServerError 추가


@api_view(["POST"])
@permission_classes([IsAuthenticated])
@parser_classes([MultiPartParser, FormParser])
def inference_api(request):
    """
    [AI 추론] 피그마 ②
    POST /ai_gateway/api/inference/

    - 로그인 후 사용 가능
    - image : ⑤ 파일 불러오기로 선택한 이미지
    - 실제 추론은 FastAPI AI 서버(AI/, :8001)가 담당
    """

    # 1️⃣ 요청 검사
    serializer = InferenceRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    image_file = serializer.validated_data["image"]

    # 2️⃣ 이미지 읽기
    image = load_image(image_file)

    # 3️⃣ AI 분석 (FastAPI 서버 호출)
    # [수정] AI 서버가 꺼져 있거나 응답이 없으면 503
    try:
        result = analyze_image(image)
    except AIServerError:
        return Response(
            {"detail": "AI 서버에 연결할 수 없습니다. 잠시 후 다시 시도해주세요."},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    # 4️⃣ 결과 반환
    return Response(
        {
            "file_name": image_file.name,
            "width": image.width,
            "height": image.height,
            **result,
        },
        status=status.HTTP_200_OK,
    )