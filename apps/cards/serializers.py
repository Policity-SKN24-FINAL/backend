from rest_framework import serializers
from .models import InfoCard, RawData, Bookmark


class InfoCardListSerializer(serializers.ModelSerializer):
    """카드 목록 / 챗봇 추천 카드용 — 가벼운 필드만."""

    category_name = serializers.CharField(source="category.category_name", read_only=True)

    class Meta:
        model  = InfoCard
        fields = ["card_id", "category_name", "type", "card_title", "intro"]


class RawDataSerializer(serializers.ModelSerializer):
    """원문 링크."""

    class Meta:
        model  = RawData
        fields = ["data_id", "data_title", "source_url"]


class InfoCardDetailSerializer(serializers.ModelSerializer):
    """카드 상세 — 요약/핵심내용/다양한입장/토론주제/원문링크 포함."""

    category_name = serializers.CharField(source="category.category_name", read_only=True)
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
            "debate_topic",
            "created_at",
            "updated_at",
            "sources",
        ]

    def get_sources(self, obj):
        raw_datas = RawData.objects.filter(category_id=obj.category_id)
        return RawDataSerializer(raw_datas, many=True).data


class BookmarkCardSerializer(serializers.ModelSerializer):
    """북마크 응답에 포함될 카드 정보."""
    category_name = serializers.CharField(source="category.category_name", read_only=True)

    class Meta:
        model  = InfoCard
        fields = ["card_id", "category_name", "type", "card_title", "intro"]


class BookmarkSerializer(serializers.ModelSerializer):
    card = BookmarkCardSerializer(read_only=True)
    card_id = serializers.PrimaryKeyRelatedField(
        queryset=InfoCard.objects.all(), source="card", write_only=True
    )

    class Meta:
        model  = Bookmark
        fields = ["id", "user", "card", "card_id", "created_at"]