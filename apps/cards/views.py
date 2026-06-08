from rest_framework import serializers, generics, status
from rest_framework.response import Response
from django.db import IntegrityError
from .models import InfoCard, Bookmark, RawData
from django.shortcuts import render, get_object_or_404


# ══════════════════════════════════════════════════════════════════════════════
# Serializers
# ══════════════════════════════════════════════════════════════════════════════

class InfoCardListSerializer(serializers.ModelSerializer):
    """
    카드 목록 / 챗봇 추천 카드용 — 가벼운 필드만
    """
    category_name = serializers.CharField(source="keyword.category.category_name", read_only=True)

    class Meta:
        model  = InfoCard
        fields = [
            "card_id",
            "category_name",
            "type",
            "card_title",
            "intro",
        ]


class SourceSerializer(serializers.ModelSerializer):
    """원문 링크"""
    class Meta:
        model  = RawData
        fields = ["data_id", "data_title", "source_url"]


class InfoCardDetailSerializer(serializers.ModelSerializer):
    """
    카드 상세 — 목록 필드 + 요약/핵심내용/다양한입장/날짜/원문링크
    """
    category_name = serializers.CharField(source="keyword.category.category_name", read_only=True)
    sources       = serializers.SerializerMethodField()

    class Meta:
        model  = InfoCard
        fields = [
            "card_id",
            "category_name",
            "type",
            "card_title",
            "intro",
            "summary",
            "core_content",
            "perspectives",
            "created_at",
            "updated_at",
            "sources",
        ]

    def get_sources(self, obj):
        """keyword_id로 연결된 RAW_DATAS의 원문 링크 반환"""
        raw_datas = RawData.objects.filter(keyword_id=obj.keyword_id)
        return SourceSerializer(raw_datas, many=True).data


class BookmarkSerializer(serializers.ModelSerializer):
    class Meta:
        model  = Bookmark
        fields = "__all__"


# ══════════════════════════════════════════════════════════════════════════════
# Views
# ══════════════════════════════════════════════════════════════════════════════

class InfoCardListView(generics.ListAPIView):
    """
    GET /cards/
    카드 목록 — 카테고리별/타입별 필터링

    Query params:
        type        : "news" | "policy"
        category_id : int
    """
    serializer_class = InfoCardListSerializer

    def get_queryset(self):
        qs        = InfoCard.objects.select_related("keyword__category").all()
        card_type = self.request.query_params.get("type")
        category  = self.request.query_params.get("category_id")
        if card_type:
            qs = qs.filter(type=card_type)
        if category:
            qs = qs.filter(keyword__category_id=category)
        return qs.order_by("-created_at")


class InfoCardDetailView(generics.RetrieveAPIView):
    """
    GET /cards/<card_id>/
    카드 상세 — 목록 필드 + 요약/핵심내용/다양한입장/원문링크
    카드 목록 클릭, 챗봇 추천 카드 클릭 모두 이 엔드포인트 사용
    """
    queryset         = InfoCard.objects.select_related("keyword__category")
    serializer_class = InfoCardDetailSerializer
    lookup_field     = "card_id"


class InfoCardBulkListView(generics.ListAPIView):
    """
    GET /cards/bulk/?ids=1,2,3
    챗봇에서 여러 카드 ID를 한 번에 조회할 때 사용
    """
    serializer_class = InfoCardListSerializer

    def get_queryset(self):
        ids_param = self.request.query_params.get("ids", "")
        try:
            ids = [int(i) for i in ids_param.split(",") if i.strip()]
        except ValueError:
            ids = []
        return InfoCard.objects.select_related("keyword__category").filter(
            card_id__in=ids
        ).order_by("-created_at")


# ── Bookmark ──────────────────────────────────────────────────────────────────

class BookmarkListCreateView(generics.ListCreateAPIView):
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
    queryset     = Bookmark.objects.all()
    lookup_field = "pk"

    def get_object(self):
        return Bookmark.objects.get(
            user_id=self.kwargs["user_id"],
            card_id=self.kwargs["card_id"],
        )
    

def card_list_page(request):
    qs        = InfoCard.objects.select_related("keyword__category").all()
    card_type = request.GET.get("type")
    category  = request.GET.get("category_id")
    if card_type:
        qs = qs.filter(type=card_type)
    if category:
        qs = qs.filter(keyword__category_id=category)
    return render(request, "cards/card_list.html", {"cards": qs.order_by("-created_at")})


def card_detail_page(request, card_id):
    card      = get_object_or_404(InfoCard.objects.select_related("keyword__category"), card_id=card_id)
    raw_datas = RawData.objects.filter(keyword_id=card.keyword_id)
    return render(request, "cards/card_detail.html", {"card": card, "sources": raw_datas})

def card_map_page(request):
    return render(request, "cards/card_map.html")