from django.contrib import admin
from django.urls import path, include
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

urlpatterns = [
    path("admin/", admin.site.urls),

    # JWT 인증
    path("api/token/",         TokenObtainPairView.as_view(), name="token-obtain"),
    path("api/token/refresh/", TokenRefreshView.as_view(),    name="token-refresh"),

    # App APIs
    path("api/cards/",    include("apps.cards.urls")),
    path("api/debates/",  include("apps.debates.urls")),
    path("api/users/",    include("apps.users.urls")),
    path("api/chatbots/", include("apps.chatbots.urls")),
]
