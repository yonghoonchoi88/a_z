from django.shortcuts import get_object_or_404, render
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import status
from rest_framework.decorators import api_view, parser_classes, permission_classes
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAdminUser, IsAuthenticated
from rest_framework.response import Response

from ai_gateway.services import AIServerError, analyze_image, load_image   # AI 서버 호출은 통로(ai_gateway)에 맡김

from .models import Device
from .serializers import DeviceSerializer, InferenceRequestSerializer


@ensure_csrf_cookie
def main_page(request):
    """
    [메인 화면] = 검사 화면 (피그마 Desktop - 1)
    GET /

    - ensure_csrf_cookie : 화면이 열릴 때 csrftoken 쿠키를 브라우저에 심어줍니다.
    → JS(api.js)가 POST 요청할 때 이 값을 X-CSRFToken 헤더로 보냅니다.
    """
    return render(request, "inspections/main.html")


@api_view(["POST"])
@permission_classes([IsAuthenticated])
@parser_classes([MultiPartParser, FormParser])
def inference_api(request):
    """
    [AI 추론] 피그마 ②
    POST /inspections/api/inference/

    - 로그인 후 사용 가능
    - image       : ⑤ 파일 불러오기로 선택한 이미지
    - device_code : 화면에서 고른 장치 (없으면 web-upload)
    - 실제 추론은 FastAPI AI 서버(AI/, :8001)가 담당 → ai_gateway 를 통해 호출
    """

    # 1️⃣ 요청 검사 (이미지 · 장치)
    serializer = InferenceRequestSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    image_file = serializer.validated_data["image"]
    device = Device.objects.get(code=serializer.validated_data["device_code"])

    # 2️⃣ 장치가 꺼져 있으면 AI 를 부르지 않고 409
    # (7번에서 이 경우도 추론 시도를 FAILED 로 저장합니다)
    if not device.is_device_on:
        return Response(
            {
                "detail": f"{device.name} 장치가 꺼져 있습니다. 장치를 켠 뒤 다시 시도해주세요.",
                "device_code": device.code,
                "is_device_on": False,
            },
            status=status.HTTP_409_CONFLICT,
        )

    # 3️⃣ 이미지 읽기
    image = load_image(image_file)

    # 4️⃣ AI 분석 (ai_gateway → FastAPI 서버)
    # AI 서버가 꺼져 있거나 응답이 없으면 503
    try:
        result = analyze_image(image)
    except AIServerError:
        return Response(
            {"detail": "AI 서버에 연결할 수 없습니다. 잠시 후 다시 시도해주세요."},
            status=status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    # 5️⃣ 결과 반환
    return Response(
        {
            "file_name": image_file.name,
            "width": image.width,
            "height": image.height,
            "device_code": device.code,
            "is_device_on": device.is_device_on,
            **result,
        },
        status=status.HTTP_200_OK,
    )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def device_list_api(request):
    """
    [장치 목록] 화면의 장치 선택 드롭다운
    GET /inspections/api/devices/

    - 로그인 후 사용 가능
    """
    devices = Device.objects.order_by("id")
    return Response(DeviceSerializer(devices, many=True).data)


@api_view(["PATCH"])
@permission_classes([IsAdminUser])
@parser_classes([JSONParser])
def device_state_api(request, code):
    """
    [장치 켜기 / 끄기] 화면의 체크박스
    PATCH /inspections/api/devices/<code>/
    body : {"is_device_on": true | false}

    - 관리자(is_staff)만 사용 가능 → 일반 사용자는 403
    """
    device = get_object_or_404(Device, code=code)

    serializer = DeviceSerializer(device, data=request.data, partial=True)
    serializer.is_valid(raise_exception=True)
    serializer.save()

    return Response(serializer.data, status=status.HTTP_200_OK)