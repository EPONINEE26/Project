# haru/care/admin.py : 관리자 페이지에 테이블 등록
from django.contrib import admin
from .models import Member, MomRecord

admin.site.register(Member)
admin.site.register(MomRecord)
