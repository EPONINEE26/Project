
from django.urls import path
from . import views

app_name='test'

urlpatterns = [
    path('', views.home, name='home'),
    path('test2/', views.test2,name='test2'),
    path('test2/write/', views.community_write, name='community_write'),
    path('test2/post/<int:pk>/', views.community_post, name='community_post'),
    path('test2/support/', views.care_support, name='care_support'),
    path('test2/clinics/', views.care_clinics, name='care_clinics'),
    path('test2/faq/', views.care_faq, name='care_faq'),
    path('test2/development/', views.care_development, name='care_development'),
    path('test2/status/', views.care_status, name='care_status'),
]
