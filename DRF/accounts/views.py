from django.contrib.auth import authenticate, login, logout

from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAdminUser, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import User
from .serializers import LoginSerializer, SignupSerializer


class SignupView(APIView):
    """
    [회원가입] 피그마 ③ · JWT STEP 03
    POST /accounts/api/signup/

    요청 예시:
    {
        "username": "user01",
        "password": "1234"
    }

    흐름:
    1. ID / PW 검사 (ID 중복이면 400)
    2. 회원 생성 (create_user → 비밀번호 해시 저장, 일반 회원 is_staff=False)
    3. 비밀번호를 뺀 회원 정보 반환 (201)
    """

    permission_classes = [AllowAny]   # 누구나 (로그인 전에 쓰는 기능)

    def post(self, request):
        # 1️⃣ 요청 검사
        serializer = SignupSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # 2️⃣ 회원 생성
        user = serializer.save()

        # 3️⃣ 응답 (비밀번호는 절대 응답에 넣지 않음)
        return Response(
            {
                "id": user.pk,
                "username": user.username,
                "message": "회원가입이 완료되었습니다.",
            },
            status=status.HTTP_201_CREATED,
        )


@api_view(["POST"])
@permission_classes([AllowAny])
def login_api(request):
    """
    [로그인] 피그마 ④
    POST /accounts/api/login/

    요청 예시:
    {
        "username": "user01",
        "password": "1234"
    }

    흐름:
    1. ID / PW 가 들어왔는지 검사
    2. authenticate() 로 ID / PW 확인
    3. 맞으면 login() → 세션 쿠키 발급
    """

    # 1️⃣ 요청 검사
    serializer = LoginSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)

    # 2️⃣ ID / PW 확인 (틀리면 None)
    user = authenticate(
        request,
        username=serializer.validated_data["username"],
        password=serializer.validated_data["password"],
    )

    if user is None:
        return Response(
            {"detail": "아이디 또는 비밀번호가 올바르지 않습니다."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    # 3️⃣ 로그인 (sessionid 쿠키 발급)
    login(request, user)

    return Response(
        {
            "id": user.pk,
            "username": user.username,
            "is_staff": user.is_staff,
            "message": "로그인 되었습니다.",
        },
        status=status.HTTP_200_OK,
    )


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def logout_api(request):
    """
    [로그아웃]
    POST /accounts/api/logout/

    - 세션을 지워서 로그아웃
    """
    logout(request)
    return Response({"message": "로그아웃 되었습니다."}, status=status.HTTP_200_OK)


class MeView(APIView):
    """
    [내 정보 · 로그인 상태 확인] JWT STEP 06
    GET /accounts/api/me/

    - 화면이 처음 열릴 때 · 로그인 직후 호출 (Authorization: Bearer <access>)
    - JWTAuthentication 이 토큰을 검증해서 request.user 에 사용자를 넣어 줌
    - 토큰 없음 · 만료 · 잘못됨 → 401
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({
            "id": request.user.pk,
            "username": request.user.username,
            "is_staff": request.user.is_staff,   # 관리자면 화면에서 장치 켜기/끄기 가능
        })


class UserListView(APIView):
    """
    [회원 목록] F-21 (관리자가 이미지 목록 · 기간 분석에서 회원을 고를 때)
    GET /accounts/api/users/

    - 관리자(is_staff)만 (IsAdminUser) → 일반 사용자는 403 · JWT STEP 08
    - 아이디순, 비밀번호 등은 넣지 않음
    """

    permission_classes = [IsAdminUser]

    def get(self, request):
        users = User.objects.order_by("username").values("id", "username", "is_staff")
        return Response(list(users))