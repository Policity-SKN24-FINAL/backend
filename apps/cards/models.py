# apps/cards/models.py

from django.db import models
from apps.users.models import User, Category


class DataKeyword(models.Model):
    """DATA_KEYWORDS — Keywords per category used for data collection."""

    keyword_id   = models.AutoField(primary_key=True, db_column="keyword_id")
    category     = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        db_column="category_id",
        related_name="keywords",
        verbose_name="카테고리",
    )
    keyword_name = models.CharField(max_length=50, verbose_name="키워드 이름")
    collected_at = models.DateTimeField(auto_now_add=True, verbose_name="데이터 수집 일시")
    updated_at   = models.DateTimeField(auto_now=True, verbose_name="데이터 갱신 일시")

    class Meta:
        db_table = "DATA_KEYWORDS"
        verbose_name = "Data Keyword"
        verbose_name_plural = "Data Keywords"

    def __str__(self):
        return f"[{self.category}] {self.keyword_name}"


class RawData(models.Model):
    """RAW_DATAS — Parent table for raw collected data (articles, bills, policies)."""

    data_title   = models.CharField(max_length=255, verbose_name="제목")
    keyword      = models.ForeignKey(
        DataKeyword,
        on_delete=models.PROTECT,
        db_column="keyword_id",
        related_name="raw_datas",
        verbose_name="키워드",
    )
    file_path    = models.CharField(max_length=255, verbose_name="파일 경로")
    source_url   = models.CharField(max_length=500, verbose_name="원문 URL")
    collected_at = models.DateTimeField(auto_now_add=True, verbose_name="수집 일시")
    updated_at   = models.DateTimeField(auto_now=True, verbose_name="갱신 일시")

    class Meta:
        db_table = "RAW_DATAS"
        verbose_name = "Raw Data"
        verbose_name_plural = "Raw Datas"

    def __str__(self):
        return self.data_title


class RawArticle(models.Model):
    """RAW_ARTICLES — Subtype of RawData for news articles."""

    data         = models.OneToOneField(
        RawData,
        on_delete=models.CASCADE,
        primary_key=True,
        db_column="data_id",
        related_name="article",
    )
    press        = models.CharField(max_length=100, verbose_name="언론사 명")
    published_at = models.DateField(verbose_name="기사 발행일")

    class Meta:
        db_table = "RAW_ARTICLES"
        verbose_name = "Raw Article"
        verbose_name_plural = "Raw Articles"

    def __str__(self):
        return f"{self.press} — {self.data.data_title}"


class RawPolicy(models.Model):
    """RAW_POLICIES — Subtype of RawData for government policies."""

    data        = models.OneToOneField(
        RawData,
        on_delete=models.CASCADE,
        primary_key=True,
        db_column="data_id",
        related_name="policy",
    )
    department  = models.CharField(max_length=100, verbose_name="소관부처")
    apply_period = models.TextField(verbose_name="신청기한")
    policy_law  = models.TextField(null=True, blank=True, verbose_name="근거법령")

    class Meta:
        db_table = "RAW_POLICIES"
        verbose_name = "Raw Policy"
        verbose_name_plural = "Raw Policies"

    def __str__(self):
        return f"[{self.department}] {self.data.data_title}"


class InfoCard(models.Model):
    """INFO_CARDS — Curated news / policy cards shown to users."""

    class CardType(models.TextChoices):
        NEWS   = "news",   "News"
        POLICY = "policy", "Policy"

    card_id       = models.AutoField(primary_key=True, db_column="card_id")
    keyword       = models.ForeignKey(
        DataKeyword,
        on_delete=models.PROTECT,
        db_column="keyword_id",
        related_name="info_cards",
        verbose_name="키워드",
    )
    type          = models.CharField(max_length=6, choices=CardType.choices, verbose_name="카드 종류")
    card_title    = models.CharField(max_length=255, verbose_name="제목")
    intro         = models.CharField(max_length=255, verbose_name="한 줄 소개")
    summary       = models.TextField(verbose_name="3~5줄 요약문")
    core_content  = models.TextField(verbose_name="핵심 내용 (배열 형태)")
    perspectives  = models.TextField(verbose_name="언론사별 입장 / 찬반 의견")
    debate_topic  = models.TextField(null=True, blank=True, verbose_name="토론 주제 (뉴스 카드 전용)")
    created_at    = models.DateTimeField(auto_now_add=True, verbose_name="발행 일시")
    updated_at    = models.DateTimeField(auto_now=True, verbose_name="업데이트 일시")
    embedded_intro = models.TextField(verbose_name="intro 임베딩 벡터값")

    class Meta:
        db_table = "INFO_CARDS"
        verbose_name = "Info Card"
        verbose_name_plural = "Info Cards"

    def __str__(self):
        return self.card_title


class Bookmark(models.Model):
    """BOOKMARKS — M:N between users and info cards (composite PK)."""

    card = models.ForeignKey(
        InfoCard,
        on_delete=models.CASCADE,
        db_column="card_id",
        related_name="bookmarks",
        verbose_name="정보 카드",
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        db_column="user_id",
        related_name="bookmarks",
        verbose_name="사용자",
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="북마크 설정 일시")

    class Meta:
        db_table        = "BOOKMARKS"
        unique_together = (("user", "card"),)
        verbose_name    = "Bookmark"
        verbose_name_plural = "Bookmarks"

    def __str__(self):
        return f"{self.user.nickname} ★ {self.card.card_title}"