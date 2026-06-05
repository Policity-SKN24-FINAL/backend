from django.db import models


class Region(models.Model):
    region_id   = models.AutoField(primary_key=True)
    sido        = models.CharField(max_length=25)
    sigungu     = models.CharField(max_length=15)

    class Meta:
        db_table = "REGIONS"

    def __str__(self):
        return f"{self.sido} {self.sigungu}"


class User(models.Model):
    GENDER_CHOICES = [("MALE", "Male"), ("FEMALE", "Female"), ("OTHER", "Other")]

    user_id           = models.AutoField(primary_key=True)
    email             = models.EmailField(max_length=255, unique=True)
    password          = models.CharField(max_length=255)
    nickname          = models.CharField(max_length=40)
    created_at        = models.DateTimeField(auto_now_add=True)
    updated_at        = models.DateTimeField(auto_now=True)
    deleted_at        = models.DateTimeField(null=True, blank=True)
    age               = models.PositiveSmallIntegerField()
    gender            = models.CharField(max_length=10, choices=GENDER_CHOICES)
    login_fail_count  = models.SmallIntegerField(default=0)
    is_temp_password  = models.SmallIntegerField(default=0)
    region            = models.ForeignKey(Region, null=True, blank=True, on_delete=models.SET_NULL, db_column="region_id")
    foul_count        = models.SmallIntegerField(default=0)

    class Meta:
        db_table = "USERS"

    def __str__(self):
        return self.nickname


class Category(models.Model):
    category_id   = models.AutoField(primary_key=True)
    category_name = models.CharField(max_length=50)

    class Meta:
        db_table = "CATEGORIES"

    def __str__(self):
        return self.category_name


class UserInterest(models.Model):
    interest_id = models.AutoField(primary_key=True)
    user        = models.ForeignKey(User, on_delete=models.CASCADE, db_column="user_id")
    category    = models.ForeignKey(Category, on_delete=models.CASCADE, db_column="category_id")

    class Meta:
        db_table = "USER_INTERESTS"
