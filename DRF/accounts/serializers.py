from django.contrib.auth import get_user_model
from django.contrib.auth.validators import UnicodeUsernameValidator
from rest_framework import serializers


User = get_user_model()


class AccSignupSerializer(serializers.Serializer):
    """
    회원가입용 Serializer

    - 피그마 ③ : ID / PW 만 받음
    - ID 글자 규칙: User 모델 · 관리자 화면과 같은 규칙 (07 4장 · RF15)
    - ID 중복 검사
    - create_user()를 사용해서 비밀번호를 해시(암호화) 저장
    """

    username = serializers.CharField(
        max_length=150,
        validators=[UnicodeUsernameValidator()],   # 글자(한글 포함) · 숫자 · @ . + - _ 만
    )

    password = serializers.CharField(
        write_only=True,
        min_length=4,
        style={"input_type": "password"},
    )

    def validate_username(self, value):
        """
        ID 중복 검사
        """
        if User.objects.filter(username=value).exists():
            raise serializers.ValidationError("이미 사용 중인 아이디입니다.")

        return value

    def create(self, validated_data):
        """
        회원 생성
        - create_user()를 사용해야 비밀번호가 해시 처리됨
        """
        return User.objects.create_user(
            username=validated_data["username"],
            password=validated_data["password"],
        )

