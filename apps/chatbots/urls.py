from django.urls import path
from django.views.generic import TemplateView
from rest_framework_simplejwt.tokens import AccessToken
from .views import (
    ChatHistoryDetailView,
    ChatHistoryListView,
    ChatMsgCardSelectView,
    ChatView,
    RecommendationsView,
    chatbot_test,
)

urlpatterns = [
    path("recommendations/", RecommendationsView.as_view(), name="chatbot-recommendations"),
    path("chat/",       ChatView.as_view(),            name="chatbot-chat"),
    path("history/",     ChatHistoryListView.as_view(),    name="chatbot-history-list"),
    path("history/<int:chat_session_id>/", ChatHistoryDetailView.as_view(), name="chatbot-history-detail"),
    path("cards/<int:chat_msg_card_id>/select/", ChatMsgCardSelectView.as_view(), name="chatbot-card-select"),
    path("test/",            chatbot_test,                  name="chatbot-test"),  # dev only
]