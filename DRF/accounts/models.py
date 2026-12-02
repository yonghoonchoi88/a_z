from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """
    사용자 모델
    - username(ID), password(PW) 는 AbstractUser 에 이미 들어있음
    - username 은 기본으로 중복 불가(unique)
    """
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.username