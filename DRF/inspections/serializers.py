from rest_framework import serializers

from .models import Device


# 업로드 최대 용량 (10MB)
MAX_UPLOAD_BYTES = 10 * 1024 * 1024

# 장치를 고르지 않고 요청하면 웹 업로드 장치로 처리
DEFAULT_DEVICE_CODE = "web-upload"


class InferenceRequestSerializer(serializers.Serializer):
    """
    AI 추론 요청 형식

    - image       : 이미지 파일 (필수)
    → ImageField 가 Pillow 로 실제로 열어서 이미지가 맞는지 검사
    - device_code : 검사한 장치 코드 (선택, 없으면 web-upload)
    """

    image = serializers.ImageField()
    device_code = serializers.CharField(required=False, default=DEFAULT_DEVICE_CODE)

    def validate_image(self, value):
        """
        용량 검사
        """
        if value.size > MAX_UPLOAD_BYTES:
            raise serializers.ValidationError("이미지는 10MB 이하만 올릴 수 있습니다.")

        return value

    def validate_device_code(self, value):
        """
        등록된 장치인지 검사
        """
        if not Device.objects.filter(code=value).exists():
            raise serializers.ValidationError("등록되지 않은 장치입니다.")

        return value


class DeviceSerializer(serializers.ModelSerializer):
    """
    장치 목록 · 상태 (화면의 장치 선택 드롭다운 · 켜짐/꺼짐 체크박스)
    """

    class Meta:  # pyright: ignore[reportIncompatibleVariableOverride]
        model = Device
        fields = ["code", "name", "type", "is_device_on"]
        read_only_fields = ["code", "name", "type"]