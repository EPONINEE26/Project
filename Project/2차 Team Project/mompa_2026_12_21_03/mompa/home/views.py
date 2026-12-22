from django.shortcuts import render,redirect
from django.conf import settings
from member.models import Member
from django.http import Http404
from django.utils import timezone
from child.models import Child, GrowthMeasurement


# 비로그인 홈
def index(request):
    return render(request, 'home/landing.html')


# 로그인 회원 홈페이지
def Member_id(request, member_id):
    # 1. 세션에 저장된 로그인 회원 ID 가져오기
    session_id = request.session.get('session_id')

    # 2. 로그인하지 않았거나 세션이 만료된 경우 로그인 페이지로 이동
    if not session_id:
        return redirect('member:login')

    # 3. URL의 회원 ID와 로그인한 회원 ID가 다르면 접근 차단
    # URL의 UUID를 문자열로 변환하여 세션 ID와 비교
    if str(member_id) != session_id:
        raise Http404

    # 4. DB에서 해당 회원이 존재하고 활성 상태인지 확인
    if not Member.objects.filter(member_id=member_id, is_active=True).exists():
        # 삭제되거나 비활성화된 회원이면 세션 삭제 후 로그인 페이지로 이동
        request.session.flush()
        return redirect('member:login')

    # 5. 본인이 처음 등록한 아이만 표시합니다.
    child = Child.objects.filter(member_id=member_id).order_by('created_at', 'child_id').first()
    has_child = child is not None
    age_days = None
    latest_height = latest_weight = latest_head = None
    if has_child:
        age_days = (timezone.localdate() - child.birth_date).days
        # 항목별로 입력한 날이 달라도 마지막 측정값을 유지합니다.
        records = GrowthMeasurement.objects.filter(child=child).order_by('-measured_date', '-growth_id')
        latest_height = records.filter(height_cm__isnull=False).first()
        latest_weight = records.filter(weight_kg__isnull=False).first()
        latest_head = records.filter(head_cm__isnull=False).first()

    # 6. 홈페이지에 전달할 데이터
    context = {
        'show_sidebar': True,  # 사이드바 표시 여부
        'has_child': has_child,
        'child': child,
        'age_days': age_days,
        'latest_height': latest_height,
        'latest_weight': latest_weight,
        'latest_head': latest_head,
    }

    # 7. 로그인 회원 홈페이지 출력
    return render(request, 'home/index.html', context)



# 로그인 상태 시연 - 아이 등록 완료
def demo_with_child(request):
    if not settings.DEBUG:
        raise Http404
    context = {
        'is_demo': True,
        'is_logged_in': True,
        'show_sidebar': True,
        'has_child': True,
    }
    return render(request, 'home/index.html', context)
