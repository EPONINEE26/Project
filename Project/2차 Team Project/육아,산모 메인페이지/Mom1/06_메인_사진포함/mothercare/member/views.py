from django.shortcuts import render
from member.models import Member


def login(request):
    if request.method == 'POST':
        member = Member.objects.filter(id=request.POST.get('id'), pw=request.POST.get('pw'))[:1]
        if member:
            request.session['session_id'] = member[0].id
            request.session['session_nickname'] = member[0].nickname
            return render(request, 'member/login.html', {'temp': 1})
        return render(request, 'member/login.html', {'temp': 0})
    return render(request, 'member/login.html')


def logout(request):
    if request.method == 'POST':
        request.session.clear()
        return render(request, 'member/login.html', {'temp': 2})
    return render(request, 'member/login.html')


def step01(request):
    if request.method == 'POST':
        id = request.POST.get('id', '').strip()
        pw = request.POST.get('pw', '')
        nickname = request.POST.get('nickname', '').strip()
        if not id or not pw or not nickname:
            return render(request, 'member/step01.html', {'error': '모든 입력칸을 확인해 주세요.'})
        if len(id) > 30 or len(pw) > 100 or len(nickname) > 60:
            return render(request, 'member/step01.html', {'error': '입력 길이를 확인해 주세요.'})
        if Member.objects.filter(id=id):
            return render(request, 'member/step01.html', {'error': '이미 있는 아이디입니다.'})
        Member.objects.create(id=id, pw=pw, nickname=nickname)
        return render(request, 'member/login.html', {'message': '회원가입이 완료되었습니다.'})
    return render(request, 'member/step01.html')
