from django.contrib.auth import views as auth
from django.urls import path
from . import views

app_name = 'babycare'
urlpatterns = [
    path('', views.home, name='home'),
    path('login/', auth.LoginView.as_view(template_name='babycare/login.html',
                                         next_page='babycare:home'), name='login'),
    path('logout/', auth.LogoutView.as_view(next_page='babycare:home'), name='logout'),
    path('signup/', views.signup, name='signup'),
    path('profile/new/', views.baby_create, name='baby_create'),
    path('records/', views.records, name='records'),
    path('records/new/', views.record_edit, name='record_new'),
    path('records/<int:pk>/edit/', views.record_edit, name='record_edit'),
    path('records/<int:pk>/delete/', views.record_delete, name='record_delete'),
    path('routine/', views.routine, name='routine'),
    path('development/', views.development, name='development'),
    path('support/', views.support, name='support'),
    path('clinics/', views.clinics, name='clinics'),
    path('guide/', views.guide, name='guide'),
    path('faq/', views.faq, name='faq'),
    path('community/', views.community, name='community'),
    path('community/new/', views.post_edit, name='post_new'),
    path('community/<int:pk>/', views.post_detail, name='post_detail'),
    path('community/<int:pk>/edit/', views.post_edit, name='post_edit'),
    path('community/<int:pk>/delete/', views.post_delete, name='post_delete'),
]
