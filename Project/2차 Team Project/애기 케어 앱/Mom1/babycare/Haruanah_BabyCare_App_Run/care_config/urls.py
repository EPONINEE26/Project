from django.urls import include, path
from care import views

urlpatterns = [
    # 첫 주소에서 아기케어·상담 홈 표시
    path('', views.home),
    # 앱 안의 상세 화면 주소로 연결
    path('baby-care/', include('care.urls')),
]
