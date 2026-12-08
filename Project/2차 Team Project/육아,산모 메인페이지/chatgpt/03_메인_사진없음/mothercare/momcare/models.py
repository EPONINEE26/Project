from django.conf import settings
from django.db import models


class CareLog(models.Model):
    MOODS = [(1, "힘들어요"), (2, "보통이에요"), (3, "괜찮아요")]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    day = models.DateField()
    sleep_hours = models.PositiveSmallIntegerField()
    mood = models.PositiveSmallIntegerField(choices=MOODS)

    class Meta:
        unique_together = [("user", "day")]
        ordering = ["-day"]


class Post(models.Model):
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    title = models.CharField(max_length=100)
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]


class Comment(models.Model):
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name="comments")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "pk"]


class Family(models.Model):
    name = models.CharField("가족 이름", max_length=40)
    code = models.CharField(max_length=32, unique=True)


class FamilyMember(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    family = models.ForeignKey(Family, on_delete=models.CASCADE)


class FamilyRecord(models.Model):
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    family = models.ForeignKey(Family, on_delete=models.CASCADE, null=True, blank=True)
    day = models.DateField("날짜")

    class Meta:
        abstract = True
        ordering = ["-day", "-id"]


class GrowthRecord(FamilyRecord):
    height = models.DecimalField("키(cm)", max_digits=5, decimal_places=1, null=True, blank=True)
    weight = models.DecimalField("몸무게(kg)", max_digits=5, decimal_places=2, null=True, blank=True)
    sleep = models.DecimalField("수면(시간)", max_digits=4, decimal_places=1, null=True, blank=True)
    feeding = models.PositiveSmallIntegerField("수유 횟수", null=True, blank=True)
    diaper = models.PositiveSmallIntegerField("배변 횟수", null=True, blank=True)
    note = models.CharField("메모", max_length=200, blank=True)


class Photo(FamilyRecord):
    title = models.CharField("제목", max_length=80)
    content_type = models.CharField(max_length=15)
    data = models.BinaryField()


class FoodRecord(FamilyRecord):
    food = models.CharField("먹은 재료 또는 음식", max_length=80)
    observation = models.CharField("식사 후 관찰한 내용", max_length=300, blank=True)


class Checklist(FamilyRecord):
    title = models.CharField("할 일 또는 일정", max_length=100)
    done = models.BooleanField(default=False)

    class Meta:
        ordering = ["done", "day", "id"]


class SupportInquiry(models.Model):
    TOPICS = [
        ("account", "로그인·계정"),
        ("family", "가족 공유"),
        ("record", "기록·사진"),
        ("technical", "이용 오류"),
        ("other", "기타"),
    ]
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    category = models.CharField("문의 유형", max_length=15, choices=TOPICS)
    title = models.CharField("제목", max_length=100)
    body = models.TextField("내용")
    response = models.TextField("관리자 답변", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class BabyPlan(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    feeding_at = models.DateTimeField("다음 수유 계획", blank=True, null=True)
    sleep_at = models.DateTimeField("다음 수면 계획", blank=True, null=True)
    diaper_at = models.DateTimeField("다음 기저귀·배변 확인 계획", blank=True, null=True)
