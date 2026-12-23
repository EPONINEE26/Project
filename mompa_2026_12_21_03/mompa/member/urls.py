from django.urls import path
from . import views

app_name = 'member'

urlpatterns = [
    path('invite_check/', views.invite_check, name='invite_check'),
    path('login/', views.login, name='login'),
    path('logout/', views.logout, name='logout'),
    path('signup/', views.signup, name='signup'),
    # 이메일 전송
    path('emailsend/', views.emailsend, name='emailsend'),
    # 인증키 확인
    path('verification_code/', views.verification_code, name='verification_code'),
    # 닉네임 중복 확인
    path('nickname_check/', views.nickname_check, name='nickname_check'),
]
