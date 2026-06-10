from django.urls import path
from django.views.generic import TemplateView
from rest_framework_simplejwt.tokens import AccessToken
from .views import ChatView, RecommendationsView, chatbot_test 

urlpatterns = [
    path("recommendations/", RecommendationsView.as_view(), name="chatbot-recommendations"),
    path("chat/",       ChatView.as_view(),            name="chatbot-chat"),
    
    path("test/",            chatbot_test,                  name="chatbot-test"),  # dev only
]