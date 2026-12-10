from datetime import date

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied

from inspections.models import InspDetectionBox, InspInferenceAttempt, InspInferenceResult

from .services import dash_get_image_stats

User = get_user_model()

OTHER_USER_MESSAGE = "다른 회원의 기록은 볼 수 없습니다."

# 조회할 수 있는 날짜 범위 — 끝값(9999-12-31 · 0001-01-01)은 시각 범위를 만들 때 넘쳐서 500 이 남 (RF37)
DATE_MIN = date(2000, 1, 1)
DATE_MAX = date(2099, 12, 31)
DATE_RANGE_MESSAGE = "날짜는 2000-01-01 ~ 2099-12-31 사이여야 합니다."


def _dash_check_date_range(value):
    if not DATE_MIN <= value <= DATE_MAX:
        raise serializers.ValidationError(DATE_RANGE_MESSAGE)


class DashRecordQuerySerializer(serializers.Serializer):
    """
    [조회 조건] 이미지 목록 · 기간 분석 공통 (?from=&to=&user=)

    - from, to : 한국시간 날짜 YYYY-MM-DD (양쪽 날짜 포함, 비우면 처음부터 / 지금까지 · 2000-01-01 ~ 2099-12-31)
    - user     : 없으면 본인 · 관리자는 회원 번호 또는 all · 일반 사용자가 다른 회원이면 403
    → 검사 후 validated_data = {"date_from", "date_to", "user"}   (user 가 None 이면 전체)
    """

    # "from" 은 파이썬 예약어라 변수 이름으로 못 씀 → date_from 으로 만들고 get_fields 에서 이름만 바꿈
    date_from = serializers.DateField(
        required=False, input_formats=["%Y-%m-%d"], validators=[_dash_check_date_range],
        error_messages={"invalid": "날짜는 YYYY-MM-DD 형식이어야 합니다."},
    )
    date_to = serializers.DateField(
        required=False, input_formats=["%Y-%m-%d"], validators=[_dash_check_date_range],
        error_messages={"invalid": "날짜는 YYYY-MM-DD 형식이어야 합니다."},
    )
    user = serializers.CharField(required=False)

    def get_fields(self):
        fields = super().get_fields()
        fields["from"] = fields.pop("date_from")
        fields["to"] = fields.pop("date_to")
        return fields

    def to_internal_value(self, data):
        # 화면이 빈 칸을 보내면(?from=) 안 보낸 것으로 처리
        data = {key: value for key, value in data.items() if value != ""}
        return super().to_internal_value(data)

    def validate(self, attrs):
        date_from, date_to = attrs.pop("from", None), attrs.pop("to", None)
        if date_from and date_to and date_from > date_to:
            raise serializers.ValidationError({"to": ["종료일은 시작일과 같거나 뒤여야 합니다."]})

        return {
            "date_from": date_from,
            "date_to": date_to,
            "user": self._resolve_user(attrs.get("user")),
        }

    def _resolve_user(self, value):
        """
        누구의 기록을 볼지 → User (None 이면 전체)
        """
        me = self.context["request"].user

        if value is None:                       # 안 보내면 본인
            return me

        # 회원 번호는 0 ~ 9 숫자만 (isdigit 만 보면 "²" 도 숫자로 보고 int() 에서 500 · RF38)
        user_id = int(value) if value.isascii() and value.isdigit() else None

        if not me.is_staff:                     # 일반 사용자는 본인 번호만 ("01" 도 본인)
            if user_id != me.pk:
                raise PermissionDenied(OTHER_USER_MESSAGE)
            return me

        if value == "all":                      # 관리자 : 전체
            return None

        user = User.objects.filter(pk=user_id).first() if user_id is not None else None
        if user is None:
            raise serializers.ValidationError({"user": ["없는 회원입니다."]})
        return user


class DashImageListSerializer(serializers.ModelSerializer):
    """
    [이미지 목록 1줄] 추론 시도 + 추론 결과 (실패한 검사는 결과 쪽이 null)
    """

    attempt_id = serializers.IntegerField(source="pk", read_only=True)
    username = serializers.CharField(source="user.username", read_only=True)
    device_code = serializers.CharField(source="device.code", read_only=True)
    decision = serializers.CharField(source="result.decision", read_only=True)       # 결과 없으면 null
    box_count = serializers.IntegerField(source="result.box_count", read_only=True)  # 결과 없으면 null

    class Meta:  # pyright: ignore[reportIncompatibleVariableOverride]
        model = InspInferenceAttempt
        fields = [
            "attempt_id", "requested_at", "username", "file_name", "device_code",
            "is_device_on", "status", "error_message", "decision", "box_count",
        ]


class DashImageBoxSerializer(serializers.ModelSerializer):
    """
    [박스 1개] 화면이 원본 이미지 위에 그릴 위치 (원본 픽셀 기준)
    """

    class Meta:  # pyright: ignore[reportIncompatibleVariableOverride]
        model = InspDetectionBox
        fields = ["label", "confidence", "x1", "y1", "x2", "y2"]


class DashImageResultSerializer(serializers.ModelSerializer):
    """
    [이미지 1장 결과] 판정 · 박스 · 이미지 지표 (03 · 4_KPI 4장)
    """

    max_confidence = serializers.SerializerMethodField()   # 추론 결과 confidence · 박스 0개면 null
    min_confidence = serializers.SerializerMethodField()
    avg_confidence = serializers.SerializerMethodField()
    boxes = DashImageBoxSerializer(many=True, read_only=True)
    classes = serializers.SerializerMethodField()

    class Meta:  # pyright: ignore[reportIncompatibleVariableOverride]
        model = InspInferenceResult
        fields = [
            "decision", "box_count", "inference_ms",
            "max_confidence", "min_confidence", "avg_confidence", "boxes", "classes",
        ]

    def to_representation(self, instance):
        self._stats = dash_get_image_stats(instance)   # 최고 · 최저 · 평균 · 클래스별을 한 번만 계산 (모두 소수 넷째 자리)
        return super().to_representation(instance)

    def get_max_confidence(self, obj):
        return self._stats["max_confidence"]

    def get_min_confidence(self, obj):
        return self._stats["min_confidence"]

    def get_avg_confidence(self, obj):
        return self._stats["avg_confidence"]

    def get_classes(self, obj):
        return self._stats["classes"]


class DashImageDetailSerializer(serializers.ModelSerializer):
    """
    [이미지 1장 상세] 추론 시도 + 결과 (실패한 검사는 result 가 null)
    """

    attempt_id = serializers.IntegerField(source="pk", read_only=True)
    username = serializers.CharField(source="user.username", read_only=True)
    file_url = serializers.SerializerMethodField()
    device_code = serializers.CharField(source="device.code", read_only=True)
    model_key = serializers.CharField(source="ai_model.model_key", read_only=True)
    result = DashImageResultSerializer(read_only=True)   # 결과 없으면 null

    class Meta:  # pyright: ignore[reportIncompatibleVariableOverride]
        model = InspInferenceAttempt
        fields = [
            "attempt_id", "requested_at", "username", "file_name", "file_url",
            "device_code", "is_device_on", "model_key", "status", "error_message", "result",
        ]

    def get_file_url(self, obj):
        return reverse("dash_image_file_api", args=[obj.pk])