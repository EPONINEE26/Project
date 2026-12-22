from django.urls import path
from . import views
from member.models import Member

app_name = 'home'

urlpatterns = [
    path('', views.index, name='index'),
    path('home/<uuid:member_id>/', views.Member_id, name='Member_id'),
    path('demo/with-child/', views.demo_with_child, name='demo_with_child'),
]
