from django.urls import path
from member import views

app_name = 'member'
urlpatterns = [
    path('login/', views.login, name='login'),
    path('logout/', views.logout, name='logout'),
    path('step01/', views.step01, name='step01'),
]
