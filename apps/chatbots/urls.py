from django.urls import path
from .views import ChatView, RecommendationsView

urlpatterns = [
    path("recommendations/", RecommendationsView.as_view(), name="chatbot-recommendations"),
    path("chat/",            ChatView.as_view(),            name="chatbot-chat"),
]
