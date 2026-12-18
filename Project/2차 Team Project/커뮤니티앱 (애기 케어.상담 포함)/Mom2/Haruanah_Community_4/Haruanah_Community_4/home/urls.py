
from django.urls import path,include
from . import views

# [삭제] 빈 이름공간은 필요 없음
# app_name = ''

urlpatterns = [
    path('', views.index,name='index'),
]
