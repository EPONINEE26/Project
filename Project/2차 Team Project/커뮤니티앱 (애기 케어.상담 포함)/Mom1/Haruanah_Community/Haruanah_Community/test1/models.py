from django.db import models

# Create your models here.

from django.conf import settings


class CommunityPost(models.Model):
    # 게시글 작성자, 분류, 제목과 본문
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    category = models.CharField(max_length=20)
    title = models.CharField(max_length=100)
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)


class CommunityComment(models.Model):
    # 특정 게시글에 연결되는 댓글과 작성자
    post = models.ForeignKey(CommunityPost, on_delete=models.CASCADE)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    body = models.CharField(max_length=300)
    created_at = models.DateTimeField(auto_now_add=True)


class BabyObservation(models.Model):
    # 로그인한 회원의 비공개 관찰 메모와 저장 시각
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    body = models.CharField(max_length=300)
    created_at = models.DateTimeField(auto_now_add=True)
