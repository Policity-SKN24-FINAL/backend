from rest_framework import generics, status
from rest_framework.response import Response
from django.db import IntegrityError
from django.shortcuts import get_object_or_404, render

from .models import InfoCard, Bookmark, RawData
from .serializers import (
    InfoCardListSerializer,
    InfoCardDetailSerializer,
    BookmarkSerializer,
)


# ── 카드 목록 ──────────────────────────────────────────────────────────────────

class InfoCardListView(generics.ListAPIView):
    """
    GET /api/cards/
    카드 목록 — 카테고리별/타입별 필터링

    Query params:
        type        : "news" | "policy"
        category_id : int
    """
    serializer_class = InfoCardListSerializer

    def get_queryset(self):
        qs        = InfoCard.objects.select_related("category").all()
        card_type = self.request.query_params.get("type")
        category  = self.request.query_params.get("category_id")
        if card_type:
            qs = qs.filter(type=card_type)
        if category:
            qs = qs.filter(category_id=category)
        return qs.order_by("-created_at")


# ── 카드 상세 ──────────────────────────────────────────────────────────────────

class InfoCardDetailView(generics.RetrieveAPIView):
    """
    GET /api/cards/<card_id>/
    카드 목록 클릭, 챗봇 추천 카드 클릭 모두 이 엔드포인트 사용
    """
    queryset         = InfoCard.objects.select_related("category")
    serializer_class = InfoCardDetailSerializer
    lookup_field     = "card_id"


# ── 카드 bulk 조회 ─────────────────────────────────────────────────────────────

class InfoCardBulkListView(generics.ListAPIView):
    """
    GET /api/cards/bulk/?ids=1,2,3
    챗봇에서 여러 카드 ID를 한 번에 조회할 때 사용
    """
    serializer_class = InfoCardListSerializer

    def get_queryset(self):
        ids_param = self.request.query_params.get("ids", "")
        try:
            ids = [int(i) for i in ids_param.split(",") if i.strip()]
        except ValueError:
            ids = []
        return InfoCard.objects.select_related("category").filter(
            card_id__in=ids
        ).order_by("-created_at")


# ── 북마크 ────────────────────────────────────────────────────────────────────

class BookmarkListCreateView(generics.ListCreateAPIView):
    """
    GET  /api/cards/bookmarks/<user_id>/
    POST /api/cards/bookmarks/<user_id>/
    """
    serializer_class = BookmarkSerializer

    def get_queryset(self):
        return Bookmark.objects.filter(user_id=self.kwargs["user_id"])

    def create(self, request, *args, **kwargs):
        try:
            return super().create(request, *args, **kwargs)
        except IntegrityError:
            return Response({"detail": "Bookmark already exists."},
                            status=status.HTTP_409_CONFLICT)


class BookmarkDeleteView(generics.DestroyAPIView):
    """
    DELETE /api/cards/bookmarks/<user_id>/cards/<card_id>/
    """
    queryset     = Bookmark.objects.all()
    lookup_field = "pk"

    def get_object(self):
        return get_object_or_404(
            Bookmark,
            user_id=self.kwargs["user_id"],
            card_id=self.kwargs["card_id"],
        )

BUS_INFO = {
    'jobs':      {'num': 1, 'name': '일자리',  'color': '#1e5c32', 'img': 'bus_half_1_transparent.png'},
    'housing':   {'num': 2, 'name': '주거',    'color': '#0d3f8a', 'img': 'bus_half_2_transparent.png'},
    'education': {'num': 3, 'name': '교육',    'color': '#94521f', 'img': 'bus_half_3_transparent.png'},
    'culture':   {'num': 4, 'name': '문화',    'color': '#561f63', 'img': 'bus_half_4_transparent.png'},
    'welfare':   {'num': 5, 'name': '생활복지', 'color': '#00635a', 'img': 'bus_half_5_transparent.png'},
    'finance':   {'num': 6, 'name': '금융',    'color': '#937220', 'img': 'bus_half_6_transparent.png'},
}

def bus_detail_view(request):
    category = request.GET.get('category', 'jobs')
    bus = BUS_INFO.get(category, BUS_INFO['jobs'])
    context = {
        'category': category,
        'bus_num': bus['num'],
        'category_name': bus['name'],
        'bus_color': bus['color'],
        'bus_img': bus['img'],
        'bus_stops': [
            {'num': v['num'], 'name': v['name'], 'color': v['color'], 'category': k}
            for k, v in BUS_INFO.items()
        ],
    }
    return render(request, 'buses/bus_detail.html', context)