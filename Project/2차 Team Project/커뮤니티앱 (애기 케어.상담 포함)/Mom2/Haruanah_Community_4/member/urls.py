# [추가] member/urls.py : /accounts/ 아래 주소 연결
from django.urls import path
from . import views

urlpatterns = [
    path('signup/', views.signup, name='signup'),        # 회원가입
    path('login/', views.member_login, name='login'),    # 로그인
    path('logout/', views.member_logout, name='logout'), # 로그아웃
]
