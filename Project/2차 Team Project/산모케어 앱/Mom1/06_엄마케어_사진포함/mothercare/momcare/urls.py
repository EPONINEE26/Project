from django.urls import path
from momcare import views

app_name = 'momcare'
urlpatterns = [
    path('', views.home, name='home'),
    path('care/', views.care, name='care'),
    path('mood/', views.mood, name='mood'),
    path('board/', views.board, name='board'),
    path('board/<int:pk>/', views.post_detail, name='post_detail'),
    path('customer-center/', views.customer_center, name='customer_center'),
    path('nutrition/', views.articles, name='articles'),
    path('support/', views.support, name='support'),
    path('clinics/', views.clinics, name='clinics'),
    path('chat/', views.chat, name='chat'),
    path('growth/', views.growth, name='growth'),
    path('photos/', views.photos, name='photos'),
    path('foods/', views.foods, name='foods'),
    path('checklist/', views.checklist, name='checklist'),
    path('status/', views.status, name='status'),
    path('care/baby-plan/', views.baby_plan, name='baby_plan'),
    path('customer-center/inquiries/', views.inquiries, name='inquiries'),
    path('family/', views.family, name='family'),
]
