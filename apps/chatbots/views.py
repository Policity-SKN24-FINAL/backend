from django.shortcuts import render
from rest_framework import serializers, generics
from .models import ChatSession, ChatMessage, ChatMsgCard, ChatSummary


# ── Serializers ───────────────────────────────────────────────────────────────

class ChatSessionSerializer(serializers.ModelSerializer):
    class Meta:
        model  = ChatSession
        fields = "__all__"


class ChatMessageSerializer(serializers.ModelSerializer):
    class Meta:
        model  = ChatMessage
        fields = "__all__"


class ChatMsgCardSerializer(serializers.ModelSerializer):
    class Meta:
        model  = ChatMsgCard
        fields = "__all__"


class ChatSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model  = ChatSummary
        fields = "__all__"


# ── Views ─────────────────────────────────────────────────────────────────────

class ChatSessionListCreateView(generics.ListCreateAPIView):
    serializer_class = ChatSessionSerializer

    def get_queryset(self):
        return ChatSession.objects.filter(user_id=self.kwargs["user_id"], is_delete=0)


class ChatSessionDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset         = ChatSession.objects.all()
    serializer_class = ChatSessionSerializer
    lookup_field     = "chat_session_id"

    def perform_destroy(self, instance):
        """Soft delete."""
        instance.is_delete = 1
        instance.save()


class ChatMessageListCreateView(generics.ListCreateAPIView):
    serializer_class = ChatMessageSerializer

    def get_queryset(self):
        return ChatMessage.objects.filter(chat_session_id=self.kwargs["chat_session_id"])


class ChatMessageDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset         = ChatMessage.objects.all()
    serializer_class = ChatMessageSerializer
    lookup_field     = "chat_msg_id"


class ChatMsgCardListCreateView(generics.ListCreateAPIView):
    serializer_class = ChatMsgCardSerializer

    def get_queryset(self):
        return ChatMsgCard.objects.filter(chat_msg_id=self.kwargs["chat_msg_id"])


class ChatMsgCardDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset         = ChatMsgCard.objects.all()
    serializer_class = ChatMsgCardSerializer
    lookup_field     = "chat_msg_card_id"


class ChatSummaryListCreateView(generics.ListCreateAPIView):
    serializer_class = ChatSummarySerializer

    def get_queryset(self):
        return ChatSummary.objects.filter(chat_session_id=self.kwargs["chat_session_id"])


class ChatSummaryDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset         = ChatSummary.objects.all()
    serializer_class = ChatSummarySerializer
    lookup_field     = "chat_summary_id"
