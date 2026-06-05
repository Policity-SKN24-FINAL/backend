# serializers.py content is imported inline in views for brevity.
# Split into serializers.py / views.py as your project grows.

from rest_framework import serializers, generics, status
from rest_framework.response import Response
from django.db import IntegrityError
from .models import InfoCard, Bookmark


# ── Serializers ───────────────────────────────────────────────────────────────

class InfoCardSerializer(serializers.ModelSerializer):
    class Meta:
        model  = InfoCard
        fields = "__all__"


class BookmarkSerializer(serializers.ModelSerializer):
    class Meta:
        model  = Bookmark
        fields = "__all__"


# ── InfoCard CRUD ─────────────────────────────────────────────────────────────

class InfoCardListCreateView(generics.ListCreateAPIView):
    serializer_class = InfoCardSerializer

    def get_queryset(self):
        qs = InfoCard.objects.all()
        card_type = self.request.query_params.get("type")
        category  = self.request.query_params.get("category_id")
        if card_type:
            qs = qs.filter(type=card_type)
        if category:
            qs = qs.filter(category_id=category)
        return qs


class InfoCardDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset         = InfoCard.objects.all()
    serializer_class = InfoCardSerializer
    lookup_field     = "card_id"


# ── Bookmark CRUD ─────────────────────────────────────────────────────────────

class BookmarkListCreateView(generics.ListCreateAPIView):
    serializer_class = BookmarkSerializer

    def get_queryset(self):
        return Bookmark.objects.filter(user_id=self.kwargs["user_id"])

    def create(self, request, *args, **kwargs):
        try:
            return super().create(request, *args, **kwargs)
        except IntegrityError:
            return Response({"detail": "Bookmark already exists."}, status=status.HTTP_409_CONFLICT)


class BookmarkDeleteView(generics.DestroyAPIView):
    queryset     = Bookmark.objects.all()
    lookup_field = "pk"  # Bookmark has no single-column PK; use default Django pk

    def get_object(self):
        return Bookmark.objects.get(user_id=self.kwargs["user_id"], card_id=self.kwargs["card_id"])
