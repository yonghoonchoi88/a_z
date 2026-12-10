from django.contrib.auth import get_user_model
from django.contrib.auth.validators import UnicodeUsernameValidator
from django.db import IntegrityError, transaction
from rest_framework import serializers


User = get_user_model()


class AccUsernameField(serializers.CharField):
    """
    아이디 칸 — 관리자 화면(Django UsernameField)과 같은 순서로 검사 (RF26)

    - 앞뒤 공백을 지운 뒤 NFKC 로 바꿈 (예: 전각 ｕｓｅｒ01 → user01). create_user() 도 저장할 때 똑같이 바꿈
    - 그다음 길이 · 글자 규칙 · 중복 검사를 모두 "바꾼 값" 으로 함 → 검사한 값 = 저장하는 값
    """

    def to_internal_value(self, data):
        return User.normalize_username(super().to_internal_value(data))


class AccSignupSerializer(serializers.Serializer):
    """
    회원가입용 Serializer

    - 피그마 ③ : ID / PW 만 받음
    - ID 글자 규칙: User 모델 · 관리자 화면과 같은 규칙 (07 4장 · RF15)
    - ID 중복 검사: 관리자 화면과 같이 대 · 소문자만 다른 아이디도 중복 (07 4장 · RF27)
    - create_user()를 사용해서 비밀번호를 해시(암호화) 저장
    """

    username = AccUsernameField(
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
        ID 중복 검사 (대 · 소문자 무시 · 관리자 화면과 같음)
        """
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError("이미 사용 중인 아이디입니다.")

        return value

    def create(self, validated_data):
        """
        회원 생성
        - create_user()를 사용해야 비밀번호가 해시 처리됨
        - 중복 검사 뒤 같은 아이디가 먼저 저장된 경우(동시 가입)도 500 이 아니라 400 (RF29)
        """
        try:
            with transaction.atomic():
                return User.objects.create_user(
                    username=validated_data["username"],
                    password=validated_data["password"],
                )
        except IntegrityError:
            raise serializers.ValidationError({"username": ["이미 사용 중인 아이디입니다."]})
