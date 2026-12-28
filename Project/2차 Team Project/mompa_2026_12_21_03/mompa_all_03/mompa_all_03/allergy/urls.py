from django.urls import path
from .owner import owner_required, reaction_image
from . import views          # 같은 폴더(allergy)의 views.py

# 앱 이름표: 템플릿에서 {% url 'allergy:home' %} 처럼 주소를 만들 때 씀
app_name = 'allergy'

# 앞부분 'allergy/' 는 mompa/urls.py 에서 붙여 줌
urlpatterns = [
    path('reaction/<uuid:public_id>/image/', owner_required(reaction_image), name='reaction_image'),
    path('', owner_required(views.allergy_home), name='home'),   # B01 알레르기 홈 → /allergy/
    path('upload/', owner_required(views.result_upload), name='upload'),   # B02 결과지 올리기 → /allergy/upload/
    path('result/<uuid:public_id>/', owner_required(views.result_check), name='result'),   # B03 읽은 결과 확인 → /allergy/result/<UUID>/
    path('result/<uuid:public_id>/status/', owner_required(views.result_status), name='result_status'),   # B03 읽는 중 → 상태 묻기 (JSON · 12/22)
    path('manual/', owner_required(views.result_manual), name='manual'),   # B04 직접 입력 → /allergy/manual/ · 빠진 재료 추가는 ?to=<결과 UUID>
    path('reaction/', owner_required(views.reaction_new), name='reaction'),   # B05 반응 기록 · 응급 안내 → /allergy/reaction/
    path('clinic/', owner_required(views.clinic_summary), name='clinic'),   # B06 진료 갈 때 보여주기 → /allergy/clinic/ · 기간 ?period=3|6|all
    path('tests/', owner_required(views.test_list), name='tests'),   # 검사 기록 목록 → /allergy/tests/
    path('reactions/', owner_required(views.reaction_list), name='reactions'),   # 반응 기록 목록 → /allergy/reactions/ · 재료 ?food=땅콩
    path('excluded/', owner_required(views.excluded_edit), name='excluded'),   # 쉬는 재료 고치기 → /allergy/excluded/
]
