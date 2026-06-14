from django.contrib import admin
from django.urls import path, include          # ← path 여기 있어야 함
from django.views.generic import TemplateView  # ← 이것도 추가
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

urlpatterns = [
    path("admin/",          admin.site.urls),

    # 페이지
    path("",         TemplateView.as_view(template_name="pages/index.html"),   name="home"),
    path("mypage/",  TemplateView.as_view(template_name="pages/mypage.html"),  name="mypage"),
    path("history/", TemplateView.as_view(template_name="pages/history.html"), name="history"),
    path("terms/",   TemplateView.as_view(template_name="pages/terms.html"),   name="terms"),
    path("privacy/", TemplateView.as_view(template_name="pages/privacy.html"), name="privacy"),

    # API
    path("cards/",             include("apps.cards.urls")),
    path("api/debates/",       include("apps.debates.urls")),
    path("api/token/",         TokenObtainPairView.as_view(), name="token_obtain"),
    path("api/token/refresh/", TokenRefreshView.as_view(),    name="token_refresh"),
    path("accounts/",          include("django.contrib.auth.urls")),
    path("member/",            include("apps.users.urls")),
    path("api/chatbots/",      include("apps.chatbots.urls")),
]