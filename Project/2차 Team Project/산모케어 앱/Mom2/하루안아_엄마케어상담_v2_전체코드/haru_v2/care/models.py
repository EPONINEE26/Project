# haru/care/models.py : 데이터베이스(SQL) 테이블 2개
from django.db import models


class Member(models.Model):
    # 추가: 회원 정보 (로그인에 사용)
    username = models.CharField(max_length=30)     # 아이디
    password = models.CharField(max_length=30)     # 비밀번호 (연습용으로 그대로 저장, 실제 서비스는 암호화 필요 - 확인 필요)
    created = models.DateTimeField(auto_now_add=True)   # 가입한 시간 자동 입력

    def __str__(self):
        return self.username


class MomRecord(models.Model):
    # 추가: 산모 상태 기록 (회원 번호로 본인 기록만 조회)
    uid = models.IntegerField()                    # 기록 주인의 회원 번호 (Member의 id)
    date = models.DateField()                      # 기록 날짜
    sleep_hours = models.IntegerField()            # 수면 시간(시간 단위)
    mood = models.CharField(max_length=10)         # 기분 (좋음, 보통, 힘듦)
    memo = models.CharField(max_length=200)        # 메모 (비워도 저장됨)
    created = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return str(self.date) + ' ' + self.mood
