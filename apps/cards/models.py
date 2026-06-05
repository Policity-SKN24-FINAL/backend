from django.db import models
from users.models import User, Category


class InfoCard(models.Model):
    TYPE_CHOICES = [("news", "News"), ("policy", "Policy")]

    card_id       = models.AutoField(primary_key=True)
    category      = models.ForeignKey(Category, on_delete=models.PROTECT, db_column="category_id")
    type          = models.CharField(max_length=10, choices=TYPE_CHOICES)
    card_title    = models.CharField(max_length=255)
    intro         = models.CharField(max_length=255)
    summary       = models.TextField()
    core_content  = models.TextField()
    perspectives  = models.TextField()
    created_at    = models.DateTimeField(auto_now_add=True)
    updated_at    = models.DateTimeField(auto_now=True)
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
        db_table   = "BOOKMARKS"
        unique_together = [("user", "card")]  # composite PK

    def __str__(self):
        return f"Bookmark(user={self.user_id}, card={self.card_id})"
