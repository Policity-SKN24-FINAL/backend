from django.db import models
from users.models import Category, User


class DataKeyword(models.Model):
    keyword_id   = models.AutoField(primary_key=True)
    category     = models.ForeignKey(Category, on_delete=models.PROTECT, db_column="category_id")
    keyword_name = models.CharField(max_length=50)
    collected_at = models.DateTimeField(auto_now_add=True)
    updated_at   = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "DATA_KEYWORDS"

    def __str__(self):
        return self.keyword_name


class InfoCard(models.Model):
    TYPE_CHOICES = [("news", "News"), ("policy", "Policy")]

    card_id       = models.AutoField(primary_key=True)
    keyword       = models.ForeignKey(DataKeyword, on_delete=models.PROTECT, db_column="keyword_id")
    type          = models.CharField(max_length=10, choices=TYPE_CHOICES)
    card_title    = models.CharField(max_length=255)
    intro         = models.CharField(max_length=255)
    summary       = models.TextField()
    core_content  = models.TextField()
    perspectives  = models.TextField()
    debate_topic  = models.TextField(null=True, blank=True)
    created_at    = models.DateTimeField(auto_now_add=True)
    updated_at    = models.DateTimeField(auto_now=True)
    embedded_intro = models.TextField()

    class Meta:
        db_table = "INFO_CARDS"

    def __str__(self):
        return self.card_title


class Bookmark(models.Model):
    # DB상 composite PK (user_id, card_id) — Django는 managed=False로 관리 제외
    user       = models.ForeignKey(User, on_delete=models.CASCADE, db_column="user_id", primary_key=True)
    card       = models.ForeignKey(InfoCard, on_delete=models.CASCADE, db_column="card_id")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "BOOKMARKS"
        managed  = False   # 테이블 직접 관리하지 않음 (composite PK 대응)
        unique_together = [("user", "card")]

    def __str__(self):
        return f"Bookmark(user={self.user_id}, card={self.card_id})"
