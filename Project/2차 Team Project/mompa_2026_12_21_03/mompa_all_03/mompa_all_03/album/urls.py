from django.urls import path
from . import live_views
from . import views          # 같은 폴더(album)의 views.py

# 앱 이름표: 템플릿에서 {% url 'album:home' %} 처럼 주소를 만들 때 씀
app_name = 'album'

# 앞부분 'album/' 은 mompa/urls.py 에서 이미 붙여 줌
# 그래서 여기 '' 는 → /album/ 이 됨
urlpatterns = [
    path('photo/<uuid:public_id>/image/', live_views.owner_route(views.photo_download, live_views.image), name='photo_image'),
    path('', live_views.owner_route(views.album_home, live_views.album_home), name='home'),   # A01 앨범 홈  →  /album/
    path('upload/', live_views.owner_route(views.photo_upload, live_views.upload), name='upload'),   # A02 사진 담기 → /album/upload/
    path('upload/consent/', live_views.owner_route(views.photo_consent), name='photo_consent'),   # A02 베스트 컷 이유 AI 동의 (POST) → 사진 담기로
    path('review/', live_views.owner_route(views.photo_review), name='review'),   # A08 확인이 필요한 사진 → /album/review/
    path('calendar/', live_views.owner_route(views.album_calendar, live_views.calendar), name='calendar'),   # A03 앨범 달력 → /album/calendar/
    path('day/<str:day>/', live_views.owner_route(views.album_day, live_views.day), name='day'),   # A03-1 날짜별 보기 → /album/day/2026-12-07/
    path('best-moments/', live_views.owner_route(views.best_moments), name='best_moments'),   # A03-1 베스트 고르는 기준 저장 (POST) → 그 날짜로
    path('scenes/', live_views.owner_route(views.album_scenes), name='scenes'),   # A10 장면별 → /album/scenes/?place=out&act=meal
    path('firsts/', live_views.owner_route(views.album_firsts), name='firsts'),   # A11 첫 순간 → /album/firsts/
    path('trash/', live_views.owner_route(views.album_trash, live_views.trash), name='trash'),   # A12 휴지통 → /album/trash/
    path('photo/<uuid:public_id>/', live_views.owner_route(views.photo_detail, live_views.detail), name='photo'),   # A04 사진 상세 → /album/photo/<UUID>/
    path('photo/<uuid:public_id>/download/', live_views.owner_route(views.photo_download, live_views.download), name='photo_download'),   # A04 사진 저장 → 파일 내려받기
    path('family/', live_views.owner_route(views.family_manage), name='family'),   # A05 가족 관리 (부모) → /album/family/
    path('join/', live_views.owner_route(views.family_join), name='join'),   # A07 가족 참여 (가입) → /album/join/?code=...
    path('wait/', live_views.owner_route(views.family_wait), name='wait'),   # A09 승인 대기 (가족) → /album/wait/
    path('news/', live_views.owner_route(views.news_latest), name='news_latest'),   # A06 가장 최근 신문으로 → /album/news/
    path('news/month/<str:ym>/', live_views.owner_route(views.news_month), name='news_month'),   # A06 월별 신문 모아보기 · PDF → /album/news/month/2026-12/
    path('news/<uuid:public_id>/', live_views.owner_route(views.news_detail), name='news'),   # A06 오늘의 신문 → /album/news/<UUID>/
]
