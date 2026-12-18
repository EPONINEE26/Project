# [추가] member/views.py : 회원가입, 로그인, 로그아웃
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST


def safe_next(next_url):
    # 우리 사이트 안의 주소('/'로 시작)만 허용하고 다른 사이트 이동은 차단
    if next_url.startswith('/') and not next_url.startswith('//') and '\\' not in next_url:
        return next_url
    return '/'


def signup(request):
    error = ''
    username = ''
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        password2 = request.POST.get('password2', '')

        if not username or len(username) > 30:
            error = '아이디는 1~30자로 입력해 주세요.'
        elif User.objects.filter(username=username).exists():
            error = '이미 사용 중인 아이디입니다.'
        elif len(password) < 8 or password.isdigit():
            error = '비밀번호는 8자 이상이며 숫자만으로 만들 수 없습니다.'
        elif password != password2:
            error = '비밀번호 확인이 일치하지 않습니다.'
        else:
            # create_user는 비밀번호를 암호화해서 저장
            user = User.objects.create_user(username=username, password=password)
            login(request, user)  # 가입 직후 로그인
            return redirect('/')

    return render(request, 'member/signup.html', {'error': error, 'username': username})


def member_login(request):
    error = ''
    username = ''
    # 로그인 전에 보려던 주소
    next_url = request.POST.get('next') or request.GET.get('next') or '/'
    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            return redirect(safe_next(next_url))
        error = '아이디 또는 비밀번호를 확인해 주세요.'

    context = {'error': error, 'username': username, 'next': next_url}
    return render(request, 'member/login.html', context)


@require_POST
def member_logout(request):
    logout(request)
    return redirect('/')
