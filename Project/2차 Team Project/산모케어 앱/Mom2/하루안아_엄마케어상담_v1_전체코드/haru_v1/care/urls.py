# haru/care/urls.py : 엄마케어·상담 앱 주소 목록
from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),                      # 홈 (메인 화면)
    path('mom/', views.mom_form, name='care_mom'),            # 산모 상태 입력
    path('mom/list/', views.mom_list, name='care_mom_list'),  # 기록 조회
    path('mind/', views.mind, name='care_mind'),              # 산후우울 자가체크
    path('orgs/', views.orgs, name='care_orgs'),              # 상담 기관 안내
    path('pedi/', views.pedi, name='care_pedi'),              # 야간·휴일 소아진료 안내
    path('chat/', views.chat, name='care_chat'),              # AI 육아상담 (기본 자료)
    path('chat/ai/', views.chat_ai, name='care_chat_ai'),     # AI 육아상담 (ajax로 호출)
    path('my/', views.my, name='care_my'),                    # 내 정보
    path('signup/', views.signup, name='signup'),             # 회원가입
    path('login/', views.login_view, name='login'),           # 로그인
    path('logout/', views.logout_view, name='logout'),        # 로그아웃
]
