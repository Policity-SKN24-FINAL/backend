import json
from rest_framework import serializers
from .models import InfoCard, RawData, Bookmark
from django.db import connection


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
    """카드 상세 — summary/perspectives를 JSON 파싱해서 반환."""

    category_name = serializers.CharField(source="category.category_name", read_only=True)
    summary       = serializers.SerializerMethodField()
    perspectives  = serializers.SerializerMethodField()
    sources       = serializers.SerializerMethodField()
    is_bookmarked = serializers.SerializerMethodField()

    class Meta:
        model  = InfoCard
        fields = [
            "card_id",
            "category_name",
            "type",
            "card_title",
            "intro",
            "summary",       # dict (파싱됨)
            "core_content",  # 순수 텍스트
            "perspectives",  # list (파싱됨)
            "debate_topic",  # 뉴스 카드만 값 있음, 정책 카드는 null
            "created_at",
            "updated_at",
            "sources",
            "is_bookmarked",
        ]

    def _parse_json(self, value):
        """JSON 문자열 → dict/list 변환. 실패 시 원본 문자열 반환."""
        if not value:
            return None
        try:
            return json.loads(value)
        except (json.JSONDecodeError, TypeError):
            return value

    def get_summary(self, obj):
        return self._parse_json(obj.summary)

    def get_perspectives(self, obj):
        return self._parse_json(obj.perspectives)

    def get_sources(self, obj):
        """
        InfoCard.source_urls (JSON 배열) → RawData + RAW_ARTICLES JOIN으로
        data_title, press, source_url 반환.
        반환 형식: [{"data_title": "...", "source_url": "...", "press": "..."}, ...]
        """
        urls = self._parse_json(obj.source_urls) or []
        if not urls:
            return []

        # RAW_DATAS + RAW_ARTICLES JOIN으로 press 조회
        placeholders = ', '.join(['%s'] * len(urls))
        with connection.cursor() as cur:
            cur.execute(
                f"""
                SELECT d.source_url, d.data_title, a.press
                FROM RAW_DATAS d
                LEFT JOIN RAW_ARTICLES a ON d.data_id = a.data_id
                WHERE d.source_url IN ({placeholders})
                """,
                urls,
            )
            rows = cur.fetchall()

        url_to_info = {
            row[0]: {"data_title": row[1], "press": row[2] or ""}
            for row in rows
        }
        return [
            {
                "data_title": url_to_info.get(url, {}).get("data_title", url),
                "source_url": url,
                "press":      url_to_info.get(url, {}).get("press", ""),
            }
            for url in urls
            if url
        ]

    def get_is_bookmarked(self, obj):
        request = self.context.get('request')
        if not request or not request.user or not request.user.is_authenticated:
            return False
        return Bookmark.objects.filter(user_id=request.user.pk, card_id=obj.card_id).exists()


class BookmarkSerializer(serializers.ModelSerializer):
    class Meta:
        model  = Bookmark
        fields = "__all__"