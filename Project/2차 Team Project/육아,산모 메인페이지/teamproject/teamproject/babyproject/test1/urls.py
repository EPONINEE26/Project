
from django.urls import path,include
from . import views

app_name = 'test'

urlpatterns = [
    path('', views.home, name='home'),
    path('test2/', views.test2, name='test2'),
    path('test2/detail/', views.care_detail, name='care_detail'),
]
