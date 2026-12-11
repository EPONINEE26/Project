from django.urls import path
from . import views

app_name = 'care'

urlpatterns = [
    path('', views.home, name='home'),
    path('support/', views.support, name='support'),
    path('clinics/', views.clinics, name='clinics'),
    path('faq/', views.faq, name='faq'),
    path('development/', views.development, name='development'),
    path('guide/', views.guide, name='guide'),
    path('status/', views.status, name='status'),
    path('records/', views.records, name='records'),
    path('predictions/', views.predictions, name='predictions'),
    path('community/', views.community, name='community'),
    path('account/', views.account, name='account'),
]
