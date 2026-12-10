from django import forms
from django.core.validators import FileExtensionValidator
from rest_framework import serializers

from .models import DEVICE_ONLY_CAMERA_MESSAGE, InspDevice


# 업로드 최대 용량 (10MB)
MAX_UPLOAD_BYTES = 10 * 1024 * 1024

# 받는 이미지 형식 (RF32 · 07 8-1) — 확장자와 실제 내용(Pillow 가 읽은 형식)을 둘 다 봄
ALLOWED_IMAGE_EXTENSIONS = ["jpg", "jpeg", "png"]
ALLOWED_IMAGE_FORMATS = {"JPEG", "PNG"}
IMAGE_FORMAT_MESSAGE = "jpg · jpeg · png 파일만 올릴 수 있습니다."

# 장치를 고르지 않고 요청하면 웹 업로드 장치로 처리
DEFAULT_DEVICE_CODE = "web-upload"


class InspImageFormField(forms.ImageField):
    """
    Django 이미지 칸의 확장자 검사를 우리 형식으로 바꿈 (RF32)
    - 기본은 Pillow 가 아는 확장자 약 80개를 받고, 틀리면 그 80개를 모두 나열한 문장을 돌려줌
    - 이미지가 열리는지(Pillow) 검사는 그대로
    """

    default_validators = [FileExtensionValidator(ALLOWED_IMAGE_EXTENSIONS, message=IMAGE_FORMAT_MESSAGE)]


class InspInferenceRequestSerializer(serializers.Serializer):
    """
    AI 추론 요청 형식

    - image       : 이미지 파일 (필수) · jpg · jpeg · png · 10MB 이하
    → ImageField 가 Pillow 로 실제로 열어서 이미지가 맞는지 검사
    - device_code : 검사한 장치 코드 (선택, 없으면 web-upload) → 검사 후 InspDevice 객체
    """

    image = serializers.ImageField(_DjangoImageField=InspImageFormField)
    device_code = serializers.CharField(required=False, default=DEFAULT_DEVICE_CODE)

    def validate_image(self, value):
        """
        용량 · 실제 형식 검사
        - 확장자만 바꾼 파일(예: GIF 를 a.png 로)도 막음 → value.image 는 ImageField 가 Pillow 로 연 결과
        """
        if value.size > MAX_UPLOAD_BYTES:
            raise serializers.ValidationError("이미지는 10MB 이하만 올릴 수 있습니다.")

        if value.image.format not in ALLOWED_IMAGE_FORMATS:
            raise serializers.ValidationError(IMAGE_FORMAT_MESSAGE)

        return value

    def validate_device_code(self, value):
        """
        등록된 장치인지 검사
        → 통과하면 코드 대신 InspDevice 객체를 돌려줌 (view 에서 다시 조회하지 않음)
        """
        device = InspDevice.objects.filter(code=value).first()
        if device is None:
            raise serializers.ValidationError("등록되지 않은 장치입니다.")

        return device


class InspDeviceSerializer(serializers.ModelSerializer):
    """
    장치 목록 · 상태 (화면의 장치 선택 드롭다운 · 켜짐/꺼짐 체크박스)
    - can_turn_off : 끌 수 있는 장치인지 (화면이 체크박스를 켤지 판단, 모델 규칙을 그대로 전달)
    """

    can_turn_off = serializers.BooleanField(read_only=True)

    class Meta:  # pyright: ignore[reportIncompatibleVariableOverride]
        model = InspDevice
        fields = ["code", "name", "type", "is_device_on", "can_turn_off"]
        read_only_fields = ["code", "name", "type"]

    def validate_is_device_on(self, value):
        """
        카메라만 끌 수 있음 (웹 업로드는 항상 켜짐)
        → DB 규칙에 걸려 500 이 나기 전에 400 + 한글 메시지로 돌려줌
        """
        device = self.instance
        if device is not None and not value and not device.can_turn_off:
            raise serializers.ValidationError(DEVICE_ONLY_CAMERA_MESSAGE)

        return value
