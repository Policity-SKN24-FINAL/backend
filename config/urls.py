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
from django.views.generic import TemplateView
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView


# ── Page views ────────────────────────────────────────────────────────────────
page = lambda t, **kw: TemplateView.as_view(template_name=t, **kw)

urlpatterns = [
    path("admin/", admin.site.urls),

    # Pages — defined before API includes to avoid prefix conflicts
    path("",                    page("pages/landing.html"),          name="landing"),
    path("login/",              page("pages/login.html"),            name="page-login"),
    path("signup/",             page("pages/signup.html"),           name="page-signup"),
    path("terms/",              page("pages/terms.html"),            name="page-terms"),
    path("cards/news/",         page("pages/news_card.html"),        name="page-news-card"),
    path("cards/policy/",       page("pages/policy_card.html"),      name="page-policy-card"),
    path("bus/stop/",           page("pages/bus_stop.html"),         name="page-bus-stop"),
    path("bus/route/",          page("pages/bus_route.html"),        name="page-bus-route"),
    path("bus/detail/",         page("pages/bus_detail.html"),       name="page-bus-detail"),
    path("bus/riding/",         page("pages/bus_riding.html"),       name="page-bus-riding"),
    path("history/",            page("pages/history.html"),          name="page-history"),
    path("mypage/profile/",     page("pages/mypage_profile.html"),   name="page-mypage-profile"),
    path("mypage/bookmark/",    page("pages/mypage_bookmark.html"),  name="page-mypage-bookmark"),
    path("mypage/withdraw/",    page("pages/mypage_withdraw.html"),  name="page-mypage-withdraw"),

    # ── API routes ────────────────────────────────────────────────────────────
    path("cards/",          include("apps.cards.urls")),
    path("api/debates/",    include("apps.debates.urls")),
    path("member/",         include("apps.users.urls")),
    path("api/chatbots/",   include("apps.chatbots.urls")),

    path("api/token/",        TokenObtainPairView.as_view(), name="token_obtain"),
    path("api/token/refresh/", TokenRefreshView.as_view(),   name="token_refresh"),

    # Django built-in auth (admin login, password reset, etc.)
    path("accounts/", include("django.contrib.auth.urls")),
]
