from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import status
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAdminUser, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import InspDevice
from .serializers import InspDeviceSerializer, InspInferenceRequestSerializer
from .services import insp_run_inference


@ensure_csrf_cookie
def insp_main_page(request):
    """
    [메인 화면] = 검사 화면 (피그마 Desktop - 1)
    GET /

    - ensure_csrf_cookie : 화면이 열릴 때 csrftoken 쿠키를 브라우저에 심어줍니다.
    → JS(api.js)가 POST 요청할 때 이 값을 X-CSRFToken 헤더로 보냅니다.
    """
    return render(request, "inspections/main.html")


class InspInferenceView(APIView):
    """
    [AI 추론] 피그마 ②
    POST /inspections/api/inference/

    - 로그인 후 사용 가능 (JWT · IsAuthenticated) · JWT STEP 07
    - image       : ⑤ 파일 불러오기로 선택한 이미지
    - device_code : 화면에서 고른 장치 (없으면 web-upload)
    - view 는 "요청 검사 → 검사 실행 → 결과를 HTTP 응답으로" 만 담당
      검사 흐름(장치 확인 · AI 추론 · 기록 저장)은 services.insp_run_inference 이 담당
    """

    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]   # 사진 파일(form-data) 받기

    def post(self, request):
        requested_at = timezone.now()   # 요청을 받은 순간 (AI 응답 시각이 아님)

        # 1️⃣ 요청 검사 (이미지 · 장치) → 잘못된 요청은 검사가 아니므로 저장하지 않음 (400)
        serializer = InspInferenceRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        image_file = serializer.validated_data["image"]
        device = serializer.validated_data["device_code"]   # validate_device_code 가 InspDevice 객체로 바꿔 둠

        # 2️⃣ 검사 실행 (실패해도 기록은 저장됨)
        attempt, result, image_size = insp_run_inference(
            user=request.user, device=device, image_file=image_file, requested_at=requested_at,
        )

        # 3️⃣ 결과 → HTTP 응답 (AI 결과가 없으면 실패한 검사)
        if result is None or image_size is None:
            if not attempt.is_device_on:   # 장치 꺼짐 → 409
                return Response(
                    {
                        "detail": f"{attempt.error_message} 장치를 켠 뒤 다시 시도해주세요.",
                        "attempt_id": attempt.pk,
                        "device_code": device.code,
                        "is_device_on": False,
                    },
                    status=status.HTTP_409_CONFLICT,
                )
            return Response(               # AI 서버 장애 → 503
                {"detail": f"{attempt.error_message} 잠시 후 다시 시도해주세요.", "attempt_id": attempt.pk},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        width, height = image_size
        return Response(
            {
                "attempt_id": attempt.pk,
                "file_name": image_file.name,
                "width": width,
                "height": height,
                "device_code": device.code,
                "is_device_on": device.is_device_on,
                **result,
            },
            status=status.HTTP_200_OK,
        )


class InspDeviceListView(APIView):
    """
    [장치 목록] 화면의 장치 선택 드롭다운
    GET /inspections/api/devices/

    - 로그인 후 사용 가능 (JWT · IsAuthenticated) · JWT STEP 07
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        devices = InspDevice.objects.order_by("id")
        return Response(InspDeviceSerializer(devices, many=True).data)


class InspDeviceStateView(APIView):
    """
    [장치 켜기 / 끄기] 화면의 체크박스
    PATCH /inspections/api/devices/<code>/
    body : {"is_device_on": true | false}

    - 관리자(is_staff)만 사용 가능 (IsAdminUser) → 일반 사용자는 403 · JWT STEP 07
    """

    permission_classes = [IsAdminUser]
    parser_classes = [JSONParser]

    def patch(self, request, code):
        device = get_object_or_404(InspDevice, code=code)

        serializer = InspDeviceSerializer(device, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()

        return Response(serializer.data, status=status.HTTP_200_OK)