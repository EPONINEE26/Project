# momcare_pjt/care/urls.py : 산모케어 앱 주소 목록
from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('chat/', views.chat, name='chat'),
    path('chat/api/', views.chat_api, name='chat_api'),
    path('body/', views.body_check, name='body_check'),
    path('mind/', views.mind_check, name='mind_check'),
    path('info/', views.info, name='info'),
    path('institutions/', views.institutions, name='institutions'),
    path('pediatric/', views.pediatric, name='pediatric'),
    path('board/', views.board_list, name='board_list'),
    path('board/write/', views.board_write, name='board_write'),
    path('board/<int:post_id>/', views.board_detail, name='board_detail'),
]
