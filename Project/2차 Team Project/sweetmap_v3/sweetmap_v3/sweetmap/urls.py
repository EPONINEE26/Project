from django.urls import path
from django.shortcuts import render
from django.http import JsonResponse
import json
from pathlib import Path
DATA=Path(__file__).resolve().parent.parent/'data.json'
def index(request):
    return render(request,'index.html')
def fruit(request):
    return JsonResponse(json.loads(DATA.read_text(encoding='utf-8')),safe=False)
urlpatterns=[path('',index),path('api/fruits/',fruit)]
from community import views
urlpatterns += [path('signup/',views.signup,name='signup'),path('login/',views.signin,name='login'),path('logout/',views.signout,name='logout'),path('community/',views.listing,name='community'),path('community/write/',views.edit,name='write'),path('community/<int:pk>/',views.detail,name='detail'),path('community/<int:pk>/edit/',views.edit,name='edit'),path('community/<int:pk>/delete/',views.delete,name='delete'),path('community/<int:pk>/comment/',views.comment_add,name='comment_add'),path('comment/<int:pk>/',views.comment_change,name='comment_change')]
