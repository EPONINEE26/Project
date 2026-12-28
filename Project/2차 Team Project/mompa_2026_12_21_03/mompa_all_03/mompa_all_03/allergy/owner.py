"""실제 회원/아이 연동. 기존 화면 시연 테스트와 운영 경로를 분리."""
from functools import wraps
from django.conf import settings
from django.shortcuts import redirect
from django.http import HttpResponse
from child.utils import get_selected_child
from record.access import active_member_id


def owner_required(view):
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        member_id = active_member_id(request)
        if not member_id:
            if getattr(settings, 'MOMPA_LEGACY_DEMO', False):
                return view(request, *args, **kwargs)
            return redirect('member:login')
        _, child = get_selected_child(request, member_id)
        if not child:
            return redirect('child:child_register')
        if request.method == "POST" and request.POST.get("selected_child_id") != str(child.pk):
            return HttpResponse("선택한 아이가 바뀌었습니다. 화면을 새로 열어 주세요.", status=409)
        request.allergy_child = child
        return view(request, *args, **kwargs)
    return wrapped


def reaction_image(request, public_id):
    from django.http import FileResponse, Http404
    from django.shortcuts import get_object_or_404
    from .models import Reaction
    child = getattr(request, 'allergy_child', None)
    if not child:
        raise Http404
    reaction = get_object_or_404(Reaction, child=child, public_id=public_id, deleted_at=None)
    if not reaction.photo:
        raise Http404
    try:
        response = FileResponse(reaction.photo.open('rb'), content_type='image/jpeg')
    except FileNotFoundError:
        raise Http404
    response['Cache-Control'] = 'private, no-store'
    response['X-Content-Type-Options'] = 'nosniff'
    return response
