# momcare_pjt/care/admin.py : 관리자 페이지에서 데이터를 볼 수 있게 등록
from django.contrib import admin
from .models import Post, Comment, CheckResult, ChatLog

admin.site.register(Post)
admin.site.register(Comment)
admin.site.register(CheckResult)
admin.site.register(ChatLog)
