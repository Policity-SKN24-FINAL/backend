from django.db import models
from apps.users.models import User
from apps.cards.models import InfoCard


class ChatSession(models.Model):
    chat_session_id = models.AutoField(primary_key=True)
    user            = models.ForeignKey(User, on_delete=models.CASCADE, db_column="user_id")
    session_title   = models.CharField(max_length=255)
    created_at      = models.DateTimeField(auto_now_add=True)
    updated_at      = models.DateTimeField(auto_now=True)
    is_delete       = models.SmallIntegerField(default=0)

    class Meta:
        db_table = "CHAT_SESSIONS"

    def __str__(self):
        return self.session_title


class ChatMessage(models.Model):
    chat_msg_id     = models.AutoField(primary_key=True)
    chat_session    = models.ForeignKey(ChatSession, on_delete=models.CASCADE, db_column="chat_session_id")
    input           = models.TextField()
    output          = models.TextField()
    is_memory       = models.SmallIntegerField()
    created_at      = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "CHAT_MESSAGES"


class ChatMsgCard(models.Model):
    chat_msg_card_id = models.AutoField(primary_key=True)
    is_selected      = models.SmallIntegerField()
    chat_msg         = models.ForeignKey(ChatMessage, on_delete=models.CASCADE, db_column="chat_msg_id")
    card             = models.ForeignKey(InfoCard, on_delete=models.CASCADE, db_column="card_id")

    class Meta:
        db_table = "CHAT_MSG_CARDS"


class ChatSummary(models.Model):
    chat_summary_id = models.AutoField(primary_key=True)
    chat_session    = models.ForeignKey(ChatSession, on_delete=models.CASCADE, db_column="chat_session_id")
    chat_summary    = models.TextField()
    state           = models.SmallIntegerField()
    created_at      = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "CHAT_SUMMARIES"
