from django.db import models


class CheckIn(models.Model):
    sleep = models.PositiveSmallIntegerField()
    meal = models.PositiveSmallIntegerField()
    mood = models.PositiveSmallIntegerField()
    pain = models.PositiveSmallIntegerField()
    energy = models.PositiveSmallIntegerField()
    note = models.CharField(max_length=240, blank=True)
    summary = models.CharField(max_length=120, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class EpdsResult(models.Model):
    score = models.PositiveSmallIntegerField()
    crisis_flag = models.BooleanField(default=False)
    result_label = models.CharField(max_length=60)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class CommunityPost(models.Model):
    nickname = models.CharField(max_length=30, default="익명 엄마")
    category = models.CharField(max_length=30, default="일상")
    title = models.CharField(max_length=100)
    content = models.TextField()
    likes = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class Comment(models.Model):
    post = models.ForeignKey(CommunityPost, related_name="comments", on_delete=models.CASCADE)
    nickname = models.CharField(max_length=30, default="익명 엄마")
    content = models.CharField(max_length=240)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]


class FamilyMember(models.Model):
    name = models.CharField(max_length=40)
    relation = models.CharField(max_length=30)
    created_at = models.DateTimeField(auto_now_add=True)


class GrowthLog(models.Model):
    weight = models.FloatField(null=True, blank=True)
    height = models.FloatField(null=True, blank=True)
    sleep_hours = models.FloatField(null=True, blank=True)
    note = models.CharField(max_length=240, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class FoodLog(models.Model):
    food_name = models.CharField(max_length=80)
    meal_type = models.CharField(max_length=30, default="이유식")
    allergy_checked = models.BooleanField(default=False)
    reaction = models.CharField(max_length=240, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class ScheduleItem(models.Model):
    title = models.CharField(max_length=100)
    schedule_date = models.DateField()
    done = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["schedule_date", "created_at"]


class PhotoMemory(models.Model):
    title = models.CharField(max_length=100)
    image_url = models.URLField(blank=True)
    note = models.CharField(max_length=240, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
