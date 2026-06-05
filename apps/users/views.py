from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView
from django.shortcuts import get_object_or_404
from .models import User, Region, Category, UserInterest
from .serializers import UserSerializer, RegionSerializer, CategorySerializer, UserInterestSerializer


# ── Regions ──────────────────────────────────────────────────────────────────

class RegionListCreateView(generics.ListCreateAPIView):
    queryset         = Region.objects.all()
    serializer_class = RegionSerializer


class RegionDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset         = Region.objects.all()
    serializer_class = RegionSerializer
    lookup_field     = "region_id"


# ── Categories ───────────────────────────────────────────────────────────────

class CategoryListCreateView(generics.ListCreateAPIView):
    queryset         = Category.objects.all()
    serializer_class = CategorySerializer


class CategoryDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset         = Category.objects.all()
    serializer_class = CategorySerializer
    lookup_field     = "category_id"


# ── Users ────────────────────────────────────────────────────────────────────

class UserListCreateView(generics.ListCreateAPIView):
    queryset         = User.objects.filter(deleted_at__isnull=True)
    serializer_class = UserSerializer


class UserDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset         = User.objects.all()
    serializer_class = UserSerializer
    lookup_field     = "user_id"

    def destroy(self, request, *args, **kwargs):
        """Soft delete — sets deleted_at instead of removing the row."""
        from django.utils import timezone
        user = self.get_object()
        user.deleted_at = timezone.now()
        user.save()
        return Response({"detail": "User soft-deleted."}, status=status.HTTP_200_OK)


# ── UserInterests ─────────────────────────────────────────────────────────────

class UserInterestListCreateView(generics.ListCreateAPIView):
    serializer_class = UserInterestSerializer

    def get_queryset(self):
        return UserInterest.objects.filter(user_id=self.kwargs["user_id"])


class UserInterestDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset         = UserInterest.objects.all()
    serializer_class = UserInterestSerializer
    lookup_field     = "interest_id"
