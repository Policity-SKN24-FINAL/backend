from django.db import models
from apps.users.models import User, Category


class DataKeyword(models.Model):
    keyword_id   = models.AutoField(primary_key=True)
    category       = models.ForeignKey(Category, on_delete=models.PROTECT,
                                       db_column="category_id")
    keyword_name = models.CharField(max_length=255)
    created_at   = models.DateTimeField(auto_now_add=True)
    updated_at   = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "DATA_KEYWORDS"

    def __str__(self):
        return self.keyword_name


class RawData(models.Model):
    data_id    = models.AutoField(primary_key=True)
    keyword    = models.ForeignKey(DataKeyword, on_delete=models.CASCADE,
                                   db_column="keyword_id", related_name="raw_datas")
    data_title = models.CharField(max_length=255)
    file_path  = models.CharField(max_length=255)
    source_url = models.CharField(max_length=500)
    collected_at = models.DateTimeField()
    updated_at   = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "RAW_DATAS"

    def __str__(self):
        return self.data_title


class InfoCard(models.Model):
    TYPE_CHOICES = [("news", "News"), ("policy", "Policy")]

    card_id        = models.AutoField(primary_key=True)
    keyword        = models.ForeignKey(DataKeyword, on_delete=models.PROTECT,
                                       db_column="keyword_id", related_name="cards")
    type           = models.CharField(max_length=10, choices=TYPE_CHOICES)
    card_title     = models.CharField(max_length=255)
    intro          = models.CharField(max_length=255)
    summary        = models.TextField()
    core_content   = models.TextField()
    perspectives   = models.TextField()
    created_at     = models.DateTimeField(auto_now_add=True)
    updated_at     = models.DateTimeField(auto_now=True)
    embedded_intro = models.TextField()

    class Meta:
        db_table = "INFO_CARDS"

    def __str__(self):
        return self.card_title


class Bookmark(models.Model):
    user       = models.ForeignKey(User, on_delete=models.CASCADE, db_column="user_id")
    card       = models.ForeignKey(InfoCard, on_delete=models.CASCADE, db_column="card_id")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table        = "BOOKMARKS"
        unique_together = [("user", "card")]

    def __str__(self):
        return f"Bookmark(user={self.user_id}, card={self.card_id})"