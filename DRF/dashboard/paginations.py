from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response


class ImagePageNumberPagination(PageNumberPagination):
    """
    [이미지 목록 페이지 나누기] SCR-002 ⑱ · 13 API명세서 5-1
    ?page=2&page_size=15 (page_size 는 없으면 15, 최대 50)
    """

    page_size = 15
    page_size_query_param = "page_size"
    max_page_size = 50

    def get_paginated_response(self, data):
        return Response({
            "count": self.page.paginator.count,   # pyright: ignore[reportOptionalMemberAccess] · 조건에 맞는 전체 건수
            "next": self.get_next_link(),
            "previous": self.get_previous_link(),
            "results": data,
        })