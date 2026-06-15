from django.contrib import admin
from django.urls import path, include
from django.views.generic import TemplateView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

urlpatterns = [
    path("admin/", admin.site.urls),

    # 페이지
    path("",         TemplateView.as_view(template_name="pages/index.html"),   name="landing"),
    path("mypage/",  TemplateView.as_view(template_name="pages/mypage.html"),  name="mypage"),
    path("history/", TemplateView.as_view(template_name="pages/history.html"), name="history"),
    path("history/", TemplateView.as_view(template_name="pages/history.html"), name="header-test"),
    path("terms/",   TemplateView.as_view(template_name="pages/terms.html"),   name="terms"),
    path("privacy/", TemplateView.as_view(template_name="pages/privacy.html"), name="privacy"),
    path("chat/", TemplateView.as_view(template_name="pages/card_chatbot.html"), name="chat"),

    # 임시 (팀원이 실제 뷰로 교체 예정)
    path("login/",   TemplateView.as_view(template_name="pages/index.html"),   name="login"),
    path("signup/",  TemplateView.as_view(template_name="pages/index.html"),   name="signup"),

    # API
    path("cards/",             include("apps.cards.urls")),
    path("api/debates/",       include("apps.debates.urls")),
    path("api/token/",         TokenObtainPairView.as_view(), name="token_obtain"),
    path("api/token/refresh/", TokenRefreshView.as_view(),    name="token_refresh"),
    path("accounts/",          include("django.contrib.auth.urls")),
    path("member/",            include("apps.users.urls")),
    path("api/chatbots/",      include("apps.chatbots.urls")),


]