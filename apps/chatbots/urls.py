from django.urls import path
from django.views.generic import TemplateView
from rest_framework_simplejwt.tokens import AccessToken
from .views import ChatView, RecommendationsView, chatbot_test, ChatSessionListView, ChatSessionDeleteView

urlpatterns = [
    path("recommendations/", RecommendationsView.as_view(),    name="chatbot-recommendations"),
    path("chat/",            ChatView.as_view(),                name="chatbot-chat"),
    path("sessions/",        ChatSessionListView.as_view(),     name="chatbot-session-list"),
    path("sessions/<int:session_id>/", ChatSessionDeleteView.as_view(), name="chatbot-session-delete"),
    path("test/",            chatbot_test,                      name="chatbot-test"),
]