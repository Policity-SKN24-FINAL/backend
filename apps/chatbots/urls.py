from django.urls import path
# from .views import (
#     ChatSessionListCreateView, ChatSessionDetailView,
#     ChatMessageListCreateView, ChatMessageDetailView,
#     ChatMsgCardListCreateView, ChatMsgCardDetailView,
#     ChatSummaryListCreateView, ChatSummaryDetailView,
# )
from .views import ChatView, RecommendationsView

# urlpatterns = [
#     # Chat Sessions
#     path("sessions/user/<int:user_id>/",                              ChatSessionListCreateView.as_view()),
#     path("sessions/<int:chat_session_id>/",                           ChatSessionDetailView.as_view()),
#     # Chat Messages
#     path("sessions/<int:chat_session_id>/messages/",                  ChatMessageListCreateView.as_view()),
#     path("messages/<int:chat_msg_id>/",                               ChatMessageDetailView.as_view()),
#     # Chat Msg Cards
#     path("messages/<int:chat_msg_id>/cards/",                         ChatMsgCardListCreateView.as_view()),
#     path("msg-cards/<int:chat_msg_card_id>/",                         ChatMsgCardDetailView.as_view()),
#     # Chat Summaries
#     path("sessions/<int:chat_session_id>/summaries/",                 ChatSummaryListCreateView.as_view()),
#     path("summaries/<int:chat_summary_id>/",                          ChatSummaryDetailView.as_view()),
# ]

urlpatterns = [
    path("recommendations/", RecommendationsView.as_view(), name="chatbot-recommendations"),
    path("chat/",            ChatView.as_view(),            name="chatbot-chat"),
]