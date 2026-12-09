from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import UserCreationForm
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_POST

from .content import CLINICS, FAQ, GROUPS, HEALTH, SUPPORT
from .forms import BabyForm, PostForm, RecordForm
from .models import Baby, CareRecord, CommunityPost


def home(request):
    latest = None
    if request.user.is_authenticated:
        latest = CareRecord.objects.filter(baby__member=request.user).first()
    return render(request, 'babycare/home.html', {'latest': latest})


def signup(request):
    form = UserCreationForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        return redirect('babycare:login')
    return render(request, 'babycare/form.html', {'form': form, 'title': '회원가입'})


@login_required
def baby_create(request):
    if Baby.objects.filter(member=request.user).exists():
        return redirect('babycare:record_new')
    form = BabyForm(request.POST if request.method == 'POST' else None)
    if request.method == 'POST' and form.is_valid():
        Baby.objects.get_or_create(member=request.user, defaults=form.cleaned_data)
        return redirect('babycare:record_new')
    return render(request, 'babycare/form.html', {'form': form, 'title': '아기 정보 등록'})


@login_required
def record_edit(request, pk=None):
    record = None
    if pk is None:
        baby = Baby.objects.filter(member=request.user).first()
        if baby is None:
            return redirect('babycare:baby_create')
    else:
        record = get_object_or_404(CareRecord, pk=pk, baby__member=request.user)
        baby = record.baby
    now = timezone.localtime()
    form = RecordForm(request.POST if request.method == 'POST' else None,
                      instance=record, initial={'record_date': now.date(), 'record_time': now.time().replace(second=0, microsecond=0)} if record is None else None)
    if request.method == 'POST' and form.is_valid():
        item = form.save(commit=False)
        item.baby = baby
        item.save()
        return redirect('babycare:records')
    return render(request, 'babycare/form.html',
                  {'form': form, 'title': '아기 상태 입력' if record is None else '돌봄 기록 수정'})


@login_required
def records(request):
    items = CareRecord.objects.filter(baby__member=request.user)
    day = request.GET.get('day', '')
    kind = request.GET.get('kind', '')
    error = ''
    if day:
        try:
            date = parse_date(day)
        except ValueError:
            date = None
        if date is None:
            items = items.none()
            error = '날짜를 다시 선택하세요.'
        else:
            items = items.filter(record_date=date)
    if kind in dict(CareRecord.KINDS):
        items = items.filter(kind=kind)
    return render(request, 'babycare/records.html',
                  {'items': items, 'day': day, 'kind': kind, 'kinds': CareRecord.KINDS, 'error': error})


@login_required
@require_POST
def record_delete(request, pk):
    get_object_or_404(CareRecord, pk=pk, baby__member=request.user).delete()
    return redirect('babycare:records')


def routine(request):
    items = []
    for code, label in CareRecord.KINDS:
        latest = None
        if request.user.is_authenticated:
            latest = CareRecord.objects.filter(baby__member=request.user, kind=code).first()
        items.append((label, latest))
    return render(request, 'babycare/routine.html', {'items': items})


def development(request):
    group = request.GET.get('group', '')
    questions = GROUPS.get(group, [])
    selected = set(request.POST.getlist('checked'))
    count = sum(1 for q in questions if q in selected)
    return render(request, 'babycare/development.html', {
        'groups': GROUPS, 'group': group, 'questions': questions, 'count': count,
        'submitted': request.method == 'POST' and bool(questions),
    })


def support(request):
    return render(request, 'babycare/info.html', {
        'title': '상담 기관', 'description': '지역 육아 지원과 상담 서비스는 운영 기관에서 확인하세요.',
        'links': [('중앙육아종합지원센터', SUPPORT)],
    })


def clinics(request):
    return render(request, 'babycare/info.html', {
        'title': '야간·휴일 소아진료', 'description': '방문 전 의료기관의 운영 시간과 접수 여부를 확인하세요.',
        'links': [('달빛어린이병원 공식 조회', CLINICS)],
    })


def guide(request):
    group = request.GET.get('group', '')
    if group == '0-5개월':
        label, url = '영유아 건강 정보 찾아보기', HEALTH
    elif group == '6-11개월':
        label, url = '이유식·영유아 식생활 정보 찾아보기', HEALTH
    else:
        label, url = '월령별 육아·발달 자료 찾아보기', SUPPORT
    return render(request, 'babycare/guide.html', {'group': group, 'groups': GROUPS, 'label': label, 'url': url})


def faq(request):
    topic = request.POST.get('topic', '')
    query = request.POST.get('query', '').strip()[:100]
    keyword = topic if topic else query
    results = []
    if request.method == 'POST' and keyword:
        results = [row for row in FAQ if row[0] in keyword]
    return render(request, 'babycare/faq.html', {
        'topics': FAQ, 'results': results, 'submitted': request.method == 'POST',
    })


def community(request):
    return render(request, 'babycare/community.html', {'posts': CommunityPost.objects.all()})


def post_detail(request, pk):
    post = get_object_or_404(CommunityPost, pk=pk)
    return render(request, 'babycare/post.html', {'post': post})


@login_required
def post_edit(request, pk=None):
    post = None
    if pk is not None:
        post = get_object_or_404(CommunityPost, pk=pk, member=request.user)
    form = PostForm(request.POST if request.method == 'POST' else None, instance=post)
    if request.method == 'POST' and form.is_valid():
        item = form.save(commit=False)
        item.member = request.user
        item.save()
        return redirect('babycare:post_detail', pk=item.pk)
    return render(request, 'babycare/form.html',
                  {'form': form, 'title': '게시글 작성' if post is None else '게시글 수정'})


@login_required
@require_POST
def post_delete(request, pk):
    get_object_or_404(CommunityPost, pk=pk, member=request.user).delete()
    return redirect('babycare:community')
