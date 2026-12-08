from django.contrib.auth.models import User
from django.db import IntegrityError
from django.http import HttpResponseNotAllowed
from django.shortcuts import redirect, render

from member.models import Member
from momcare.session_owner import session_owner


def login(request):
    if request.method == "GET":
        return render(request, "member/login.html")
    if request.method == "POST":
        id = request.POST.get("id", "").strip()
        pw = request.POST.get("pw", "")
        qs = Member.objects.filter(id=id, pw=pw).first()
        if qs:
            # 기존 기록과 연결할 회원 번호가 없으면 처음 로그인할 때 생성
            owners = User.objects.filter(username=qs.id)
            if not owners:
                try:
                    User.objects.create_user(username=qs.id, first_name=qs.nickname)
                except IntegrityError:
                    pass
            owner = User.objects.filter(username=qs.id, is_active=True, is_staff=False).first()
            if owner:
                request.session.clear()
                request.session["session_id"] = qs.id
                request.session["session_nickname"] = qs.nickname
                context = {"temp": 1, "id": id}
                return render(request, "member/login.html", context)
        context = {"temp": 0, "id": id}
        return render(request, "member/login.html", context)
    return HttpResponseNotAllowed(["GET", "POST"])


def logout(request):
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    request.session.clear()
    context = {"temp": 2}
    return render(request, "member/login.html", context)


def signup(request):
    owner = session_owner(request)
    if owner:
        return redirect("momcare:home")
    id = ""
    nickname = ""
    error = ""
    if request.method == "POST":
        id = request.POST.get("id", "").strip()
        nickname = request.POST.get("nickname", "").strip()
        pw = request.POST.get("pw", "")
        pw_again = request.POST.get("pw_again", "")
        if not 1 <= len(id) <= 30 or not id.isalnum():
            error = "실습용 아이디는 1~30자의 글자나 숫자로 입력하세요."
        elif not 1 <= len(nickname) <= 60:
            error = "실습용 닉네임을 1~60자로 입력하세요."
        elif not 1 <= len(pw) <= 100:
            error = "실습용 비밀번호는 1~100자로 입력하세요."
        elif pw != pw_again:
            error = "비밀번호 확인이 일치하지 않습니다."
        elif Member.objects.filter(id=id) or User.objects.filter(username=id):
            error = "이미 사용 중인 아이디입니다."
        else:
            try:
                Member.objects.create(id=id, pw=pw, nickname=nickname)
            except IntegrityError:
                error = "이미 사용 중인 아이디입니다."
            else:
                return redirect("member:login")
    return render(request, "member/signup.html", {
        "title": "실습용 회원가입", "username": id, "nickname": nickname,
        "error": error, "button": "실습 계정 만들기",
    })


