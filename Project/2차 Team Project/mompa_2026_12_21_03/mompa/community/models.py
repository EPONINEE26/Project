from django.db import models
from django.conf import settings

# 글은 회원에, 상태 기록은 아이에 연결
from member.models import Member   # 팀 회원
from child.models import Child     # 아이

class CommunityPost(models.Model):
    # 게시글 작성자, 분류, 제목과 본문
    # 원본: author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    # 팀 회원은 Member이고, 설계도 컬럼은 post_id, member_id
    id = models.BigAutoField(primary_key=True, db_column='post_id')
    author = models.ForeignKey(Member, on_delete=models.CASCADE, db_column='member_id')
    # author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    category = models.CharField(max_length=20)
    # 설계도는 제목 VARCHAR(200), 본문 컬럼 content 
    title = models.CharField(max_length=200)
    body = models.TextField(db_column='content')
    # title = models.CharField(max_length=100)
    # body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # 지정하지 않으면 Django가 앱 이름과 모델 이름을 조합하여 테이블 이름을 자동으로 생성
    # 게시글 모델의 추가 설정 정의
    class Meta:
        # Django의 기본 테이블명 대신 DB 설계도의 community_post 테이블명 지정
        db_table = 'community_post'

class CommunityComment(models.Model):
    # 특정 게시글에 연결되는 댓글과 작성자
    # 설계도의 컬럼 이름과 TEXT 형식에 맞춤
    id = models.BigAutoField(primary_key=True, db_column='comment_id')
    author = models.ForeignKey(Member, on_delete=models.CASCADE, db_column='member_id')
    body = models.TextField(db_column='content')
    post = models.ForeignKey(CommunityPost, on_delete=models.PROTECT)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    body = models.CharField(max_length=300)
    created_at = models.DateTimeField(auto_now_add=True)

    # 지정하지 않으면 Django가 앱 이름과 모델 이름을 조합하여 테이블 이름을 자동으로 생성
    # 댓글 모델의 추가 설정 정의
    class Meta:
        # Django의 기본 테이블명 대신 DB 설계도의 community_comment 테이블명 지정
        db_table = 'community_comment'

class BabyObservation(models.Model):
    # 로그인한 회원의 비공개 관찰 메모와 저장 시각
    # created_at = models.DateTimeField(auto_now_add=True)
    id = models.BigAutoField(primary_key=True, db_column='status_id')
    # 아기 상태 기록과 기존 Child 모델의 외래키 연결
    # 아이 번호 필수 지정 및 연결된 기록이 존재하는 아이의 삭제 방지
    child = models.ForeignKey(Child, on_delete=models.PROTECT)
    temperature = models.DecimalField(max_digits=4, decimal_places=1, null=True, blank=True)
    body = models.CharField(max_length=200, db_column='condition_note')
    created_at = models.DateTimeField(auto_now_add=True, db_column='recorded_at')

    # 지정하지 않으면 Django가 앱 이름과 모델 이름을 조합하여 테이블 이름을 자동으로 생성
    # 아기 상태 기록 모델의 추가 설정 정의
    class Meta:
        # Django의 기본 테이블명 대신 DB 설계도의 baby_status 테이블명 지정
        db_table = 'baby_status'



