from rest_framework import serializers
from .models import User, Region, Category, UserInterest


class RegionSerializer(serializers.ModelSerializer):
    class Meta:
        model  = Region
        fields = "__all__"


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model  = Category
        fields = "__all__"


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model  = User
        fields = "__all__"
        extra_kwargs = {"password": {"write_only": True}}

    def create(self, validated_data):
        # Hash password in real usage: make_password(validated_data['password'])
        return super().create(validated_data)


class UserInterestSerializer(serializers.ModelSerializer):
    class Meta:
        model  = UserInterest
        fields = "__all__"
