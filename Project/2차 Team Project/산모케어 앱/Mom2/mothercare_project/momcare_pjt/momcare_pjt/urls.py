# momcare_pjt/momcare_pjt/urls.py : 프로젝트 전체 주소 연결
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('care.urls')),   # 추가: 주소를 care 앱의 urls.py로 넘김
]
