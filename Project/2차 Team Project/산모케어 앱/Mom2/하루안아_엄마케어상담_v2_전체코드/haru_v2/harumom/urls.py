# haru/harumom/urls.py : 프로젝트 전체 주소 연결
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('care.urls')),   # 추가: 모든 주소를 care 앱으로 넘김
]
