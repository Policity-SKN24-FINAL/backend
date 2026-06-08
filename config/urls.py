"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from rest_framework_simplejwt.tokens import RefreshToken


@login_required
def chatbot_test(request):
    token = RefreshToken.for_user(request.user)
    return render(request, "chatbot_test.html", {"jwt_access": str(token.access_token)})


urlpatterns = [
    path("admin/",                  admin.site.urls),

    path('cards/', include('cards.urls')),

    # Test UI
    path("test/chatbot/",           chatbot_test, name="chatbot-test"),

    # Auth — POST {"username":..,"password":..} → {"token": "..."}
    # path("api/users/token/",        obtain_auth_token, name="api-token-auth"),
    # path('api/token/',         TokenObtainPairView.as_view(),  name='token_obtain_pair'),
    # path('api/token/refresh/', TokenRefreshView.as_view(),     name='token_refresh'),
    path('api/token/',         TokenObtainPairView.as_view(), name='token_obtain'),
    path('api/token/refresh/', TokenRefreshView.as_view(),    name='token_refresh'),

    # Auth views (login/logout)
    path("accounts/", include("django.contrib.auth.urls")),

    # App APIs
    path("api/users/",              include("apps.users.urls")),
    path("api/chatbots/",           include("apps.chatbots.urls")),
]
