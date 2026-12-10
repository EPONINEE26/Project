# momcare_pjt/care/models.py : 데이터베이스(SQL) 테이블 4개
from django.db import models


class Post(models.Model):
    # 추가: 커뮤니티 게시판 글
    title = models.CharField(max_length=100)
    writer = models.CharField(max_length=30)      # 닉네임만 받음 (실명 입력 금지 안내)
    content = models.TextField()
    created = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class Comment(models.Model):
    # 추가: 게시판 댓글 (Post와 연결)
    post = models.ForeignKey(Post, on_delete=models.CASCADE)
    writer = models.CharField(max_length=30)
    content = models.CharField(max_length=300)
    created = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.content


class CheckResult(models.Model):
    # 추가: 산모 상태 체크 / 산후우울 자가체크 결과 저장
    kind = models.CharField(max_length=20)        # 'body' 또는 'mind'
    score = models.IntegerField()
    level = models.CharField(max_length=30)
    created = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.kind + ' ' + self.level


class ChatLog(models.Model):
    # 추가: AI 육아질문상담 기록
    question = models.TextField()
    answer = models.TextField()
    created = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.question[:30]
