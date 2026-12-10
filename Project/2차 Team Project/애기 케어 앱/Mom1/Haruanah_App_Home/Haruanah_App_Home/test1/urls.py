
from django.urls import path,include
from . import views

app_name='test'

urlpatterns = [
    path('', views.home, name='home'),
    path('test2/', views.test2,name='test2'),
    path('test2/support/', views.care_support, name='care_support'),
    path('test2/clinics/', views.care_clinics, name='care_clinics'),
    path('test2/faq/', views.care_faq, name='care_faq'),
    path('test2/development/', views.care_development, name='care_development'),
    path('test2/guide/', views.care_guide, name='care_guide'),
    path('test2/status/', views.care_status, name='care_status'),
    path('test2/records/', views.care_records, name='care_records'),
    path('test2/predictions/', views.care_predictions, name='care_predictions'),
    path('test2/community/', views.care_community, name='care_community'),
    path('test2/account/', views.care_account, name='care_account'),
    path('test2/notifications/', views.care_notifications, name='care_notifications'),
]
