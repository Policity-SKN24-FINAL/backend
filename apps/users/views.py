from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView
from django.shortcuts import get_object_or_404
from django.contrib.auth.hashers import make_password, check_password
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


# ── 비밀번호 변경 ──────────────────────────────────────────────────────────────

class ChangePasswordView(APIView):
    """
    POST /member/<user_id>/password/
    현재 비밀번호 확인 후 새 비밀번호로 변경

    Request body:
        { "current_password": "...", "new_password": "..." }
    """
    def post(self, request, user_id):
        user = get_object_or_404(User, user_id=user_id)
        current_pw = request.data.get("current_password", "")
        new_pw     = request.data.get("new_password", "")

        if not current_pw or not new_pw:
            return Response(
                {"detail": "현재 비밀번호와 새 비밀번호를 모두 입력해주세요."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not check_password(current_pw, user.password):
            return Response(
                {"detail": "현재 비밀번호가 일치하지 않습니다."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user.password = make_password(new_pw)
        user.save(update_fields=["password"])
        return Response({"detail": "비밀번호가 변경되었습니다."}, status=status.HTTP_200_OK)


# ── 회원 탈퇴 (비번 확인 후 soft delete) ────────────────────────────────────────

class WithdrawView(APIView):
    """
    POST /member/<user_id>/withdraw/
    현재 비밀번호 확인 후 탈퇴 처리

    Request body:
        { "current_password": "..." }
    """
    def post(self, request, user_id):
        from django.utils import timezone
        user = get_object_or_404(User, user_id=user_id)
        current_pw = request.data.get("current_password", "")

        if not current_pw:
            return Response(
                {"detail": "현재 비밀번호를 입력해주세요."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not check_password(current_pw, user.password):
            return Response(
                {"detail": "비밀번호가 일치하지 않습니다."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user.deleted_at = timezone.now()
        user.save(update_fields=["deleted_at"])
        return Response({"detail": "탈퇴 처리되었습니다."}, status=status.HTTP_200_OK)


# ── UserInterests ─────────────────────────────────────────────────────────────

class UserInterestListCreateView(generics.ListCreateAPIView):
    serializer_class = UserInterestSerializer

    def get_queryset(self):
        return UserInterest.objects.filter(user_id=self.kwargs["user_id"])


class UserInterestDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset         = UserInterest.objects.all()
    serializer_class = UserInterestSerializer
    lookup_field     = "interest_id"