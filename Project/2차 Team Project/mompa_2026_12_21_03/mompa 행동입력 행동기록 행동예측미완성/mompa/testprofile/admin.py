from django.contrib import admin
from testprofile.models import TestMember,TestChild

#테스트 회원 등록
admin.site.register(TestMember) 
#테스트 아이 프로필 등록
admin.site.register(TestChild) 
