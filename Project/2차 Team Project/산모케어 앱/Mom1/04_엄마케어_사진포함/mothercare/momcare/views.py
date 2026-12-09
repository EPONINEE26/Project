from datetime import datetime, timedelta, timezone
from urllib.parse import quote

import pandas as pd
from django.conf import settings
from django.contrib.auth.models import User
from django.db import IntegrityError
from django.http import HttpResponseNotAllowed, Http404, JsonResponse
from django.shortcuts import redirect, render

from member.models import Member
from momcare.models import CareLog, Comment, GrowthRecord, Post, SupportInquiry, BabyPlan
from momcare.resources import FAQ


from momcare.session_owner import session_owner

KOREA_TIME = timezone(timedelta(hours=9))

def home(request):
    owner = session_owner(request)
    summary = {}
    if owner:
        # 기록 조회와 평균 계산에 사용하는 최근 7개 수면값
        logs = CareLog.objects.filter(user=owner).order_by("-day")[:7]
        sleep_hours = []
        for log in logs:
            sleep_hours.append(log.sleep_hours)

        if sleep_hours:
            summary = {
                "count": len(sleep_hours),
                "average": round(sum(sleep_hours) / len(sleep_hours), 1),
                "latest": sleep_hours[0],
                "low": min(sleep_hours),
                "high": max(sleep_hours),
            }

    return render(request, "momcare/home.html", {"summary": summary})


def login(request):
    if request.method == "GET":
        return render(request, "momcare/login.html")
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
                return render(request, "momcare/login.html", context)
        context = {"temp": 0, "id": id}
        return render(request, "momcare/login.html", context)
    return HttpResponseNotAllowed(["GET", "POST"])


def logout(request):
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    request.session.clear()
    context = {"temp": 2}
    return render(request, "momcare/login.html", context)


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
                return redirect("momcare:login")
    return render(request, "momcare/form.html", {
        "title": "실습용 회원가입", "username": id, "nickname": nickname,
        "error": error, "button": "실습 계정 만들기",
    })


def status(request):
    owner = session_owner(request)
    if not owner:
        return redirect("momcare:login")
    today = datetime.now(KOREA_TIME).date()
    current = CareLog.objects.filter(user=owner, day=today)
    sleep_hours = ""
    mood_value = ""
    error = ""
    if current:
        sleep_hours = current[0].sleep_hours
        mood_value = str(current[0].mood)
    if request.method == "POST":
        sleep_hours = request.POST.get("sleep_hours", "").strip()
        mood_value = request.POST.get("mood", "")
        if sleep_hours.isdecimal() and len(sleep_hours) <= 2 and int(sleep_hours) <= 24 and mood_value in ["1", "2", "3"]:
            if current:
                current.update(sleep_hours=int(sleep_hours), mood=int(mood_value))
            else:
                try:
                    CareLog.objects.create(user=owner, day=today, sleep_hours=int(sleep_hours), mood=int(mood_value))
                except IntegrityError:
                    current.update(sleep_hours=int(sleep_hours), mood=int(mood_value))
            return redirect("momcare:status")
        error = "수면 시간은 0~24 사이의 정수로 입력하고 기분을 선택하세요."
    logs = CareLog.objects.filter(user=owner).order_by("-day")[:7]
    average = None
    if logs:
        total = 0
        for log in logs:
            total += log.sleep_hours
        average = round(total / len(logs), 1)
    return render(request, "momcare/status.html", {"logs": logs, "average": average, "sleep_hours": sleep_hours, "mood_value": mood_value, "error": error})


def mood(request):
    error = ""
    result = ""
    if request.method == "POST":
        answers = {}
        for key in ["low", "interest", "daily", "urgent"]:
            answers[key] = request.POST.get(key, "")
            if answers[key] not in ["yes", "no"]:
                error = "모든 문항에 답해 주세요."
        if not error:
            if answers["urgent"] == "yes":
                result = "지금은 즉시 도움을 받으세요. 자신이나 아기의 안전이 위협받으면 119에 연락하세요. 가까운 사람에게 지금 와 달라고 요청하세요."
            elif "yes" in [answers["low"], answers["interest"], answers["daily"]]:
                result = "표시한 어려움을 산부인과·정신건강의학과 또는 지역 정신건강복지센터에 알려보세요."
            else:
                result = "평소와 다른 변화가 느껴지거나 걱정된다면 응답과 관계없이 의료진이나 상담기관에 문의하세요."
    return render(request, "momcare/mood.html", {"error": error, "result": result})


def articles(request):
    category = request.GET.get("category", "")
    frame = pd.read_csv(settings.BASE_DIR / "momcare/data/articles.csv")
    if category in ["영양", "운동"]:
        frame = frame[frame["category"] == category]
    return render(request, "momcare/articles.html", {"articles": frame.to_dict("records"), "category": category})


def support(request):
    return render(request, "momcare/support.html")


def clinics(request):
    frame = pd.read_csv(settings.BASE_DIR / "momcare/data/hospitals.csv")
    regions = sorted(frame["region"].unique())
    region = request.GET.get("region", "")
    if region:
        frame = frame[frame["region"] == region]
    clinics = frame.to_dict("records")
    for clinic in clinics:
        clinic["map_url"] = "https://map.kakao.com/link/search/" + quote(clinic["address"])
    return render(request, "momcare/clinics.html", {"clinics": clinics, "regions": regions, "region": region})


def chat(request):
    return render(request, "momcare/chat.html", {
        "faq": FAQ,
    })


def chat_answer(request):
    owner = session_owner(request)
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    topic = request.POST.get("topic", "")
    question = request.POST.get("question", "").strip()
    if topic in FAQ and not question:
        return JsonResponse(FAQ[topic])
    if not question or len(question) > 300:
        return JsonResponse({"error": "질문을 1~300자로 입력하세요."}, status=400)
    if not owner:
        return JsonResponse({"error": "직접 질문하려면 로그인하세요."}, status=403)
    # 질문에서 자료 검색에 쓰는 단어 확인
    keywords = {
        "sleep": ["수면", "재워", "자는 자세", "잠자리", "낮잠"],
        "vaccine": ["예방접종", "접종", "백신"],
        "nutrition": ["모유 수유", "수유 중", "산모 식사", "수유할 때"],
        "night": ["휴일", "야간", "달빛", "진료기관", "소아과"],
    }
    normalized = question.replace(" ", "")
    blocked = ["응급", "고열", "열이", "열나요", "토해", "호흡", "약", "아파", "증상", "출혈", "경련"]
    if any(word in normalized for word in blocked):
        return JsonResponse({"error": "아기 증상이나 약은 의료진에게 문의하세요. 긴급 상황은 119로 연락하세요."}, status=422)
    matches = []
    for key, words in keywords.items():
        if any(word.replace(" ", "") in normalized for word in words):
            matches.append(key)
    if len(matches) == 1:
        return JsonResponse(FAQ[matches[0]])
    return JsonResponse({"error": "한 가지 주제를 질문하거나 위의 자료를 선택하세요."}, status=422)


def board(request):
    query = request.GET.get("q", "").strip()[:100]
    posts = Post.objects.all()
    if query:
        posts = posts.filter(title__icontains=query)
    page_size = 12
    last_page = max(1, (posts.count() + page_size - 1) // page_size)
    requested = request.GET.get("page", "1")
    page_number = 1
    if requested.isdecimal() and len(requested) <= 10:
        page_number = int(requested)
    page_number = max(1, min(page_number, last_page))
    start = (page_number - 1) * page_size
    page_posts = posts[start:start + page_size]
    return render(request, "momcare/board.html", {
        "page": page_posts, "query": query, "page_number": page_number,
        "last_page": last_page, "previous_page": page_number - 1,
        "next_page": page_number + 1,
    })


def post_detail(request, pk):
    owner = session_owner(request)
    posts = Post.objects.filter(pk=pk)[:1]
    if not posts:
        raise Http404
    post = posts[0]
    comment_body = ""
    error = ""
    if request.method == "POST":
        if not owner:
            return redirect("momcare:login")
        comment_body = request.POST.get("body", "").strip()
        if 1 <= len(comment_body) <= 500:
            Comment.objects.create(post=post, author=owner, body=comment_body)
            return redirect("momcare:post_detail", pk=pk)
        error = "댓글을 1~500자로 입력하세요."
    comments = post.comments.all()
    return render(request, "momcare/post.html", {"post": post, "comment_body": comment_body, "comments": comments, "error": error})


def post_write(request):
    owner = session_owner(request)
    if not owner:
        return redirect("momcare:login")
    title = ""
    body = ""
    error = ""
    if request.method == "POST":
        title = request.POST.get("title", "").strip()
        body = request.POST.get("body", "").strip()
        if 1 <= len(title) <= 100 and 1 <= len(body) <= 2000:
            post = Post.objects.create(author=owner, title=title, body=body)
            return redirect("momcare:post_detail", pk=post.pk)
        error = "제목과 내용을 길이 제한에 맞춰 입력하세요."
    return render(request, "momcare/form.html", {"title": "게시글 쓰기", "post_inputs": True, "post_title": title, "post_body": body, "error": error, "button": "등록"})


def post_edit(request, pk):
    owner = session_owner(request)
    if not owner:
        return redirect("momcare:login")
    posts = Post.objects.filter(pk=pk, author=owner)
    if not posts:
        raise Http404
    title = posts[0].title
    body = posts[0].body
    error = ""
    if request.method == "POST":
        title = request.POST.get("title", "").strip()
        body = request.POST.get("body", "").strip()
        if 1 <= len(title) <= 100 and 1 <= len(body) <= 2000:
            posts.update(title=title, body=body)
            return redirect("momcare:post_detail", pk=pk)
        error = "제목과 내용을 길이 제한에 맞춰 입력하세요."
    return render(request, "momcare/form.html", {"title": "게시글 수정", "post_inputs": True, "post_title": title, "post_body": body, "error": error, "button": "저장"})


def post_delete(request, pk):
    owner = session_owner(request)
    if not owner:
        return redirect("momcare:login")
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    posts = Post.objects.filter(pk=pk, author=owner)[:1]
    if not posts:
        raise Http404
    post = posts[0]
    post.delete()
    return redirect("momcare:board")



def care(request):
    owner = session_owner(request)
    baby = None
    plan = None
    if owner:
        # 내 계정이 오늘 입력한 가장 최근 생활기록 조회
        babies = GrowthRecord.objects.filter(owner=owner, day=datetime.now(KOREA_TIME).date())[:1]
        plans = BabyPlan.objects.filter(user=owner)[:1]
        if babies:
            baby = babies[0]
        if plans:
            plan = plans[0]
    return render(request, "momcare/care.html", {"baby": baby, "plan": plan})


def customer_center(request):
    return render(request, "momcare/customer_center.html")


def inquiries(request):
    owner = session_owner(request)
    if not owner:
        return redirect("momcare:login")
    category = ""
    title = ""
    body = ""
    error = ""
    if request.method == "POST":
        category = request.POST.get("category", "")
        title = request.POST.get("title", "").strip()
        body = request.POST.get("body", "").strip()
        valid_category = False
        for key, label in SupportInquiry.TOPICS:
            if key == category:
                valid_category = True
        if valid_category and 1 <= len(title) <= 100 and 1 <= len(body) <= 2000:
            SupportInquiry.objects.create(author=owner, category=category, title=title, body=body)
            return redirect("momcare:inquiries")
        error = "문의 유형, 제목, 내용을 확인하세요."
    entries = SupportInquiry.objects.filter(author=owner).order_by("-created_at", "-pk")
    return render(request, "momcare/inquiries.html", {"topics": SupportInquiry.TOPICS, "category": category,
                  "inquiry_title": title, "body": body, "error": error, "entries": entries})


def baby_plan(request):
    owner = session_owner(request)
    if not owner:
        return redirect("momcare:login")
    plans = BabyPlan.objects.filter(user=owner)
    values = {"feeding_at": "", "sleep_at": "", "diaper_at": ""}
    error = ""
    if request.method == "POST":
        dates = {}
        for key in values:
            value = request.POST.get(key, "")
            values[key] = value
            dates[key] = None
            if value:
                try:
                    dates[key] = datetime.strptime(value, "%Y-%m-%dT%H:%M").replace(tzinfo=KOREA_TIME)
                except ValueError:
                    error = "날짜와 시간을 올바르게 입력하세요."
        if not error:
            if plans:
                plans.update(feeding_at=dates["feeding_at"], sleep_at=dates["sleep_at"], diaper_at=dates["diaper_at"])
            else:
                try:
                    BabyPlan.objects.create(user=owner, feeding_at=dates["feeding_at"], sleep_at=dates["sleep_at"], diaper_at=dates["diaper_at"])
                except IntegrityError:
                    plans.update(feeding_at=dates["feeding_at"], sleep_at=dates["sleep_at"], diaper_at=dates["diaper_at"])
            return redirect("momcare:care")
    elif plans:
        if plans[0].feeding_at:
            values["feeding_at"] = plans[0].feeding_at.astimezone(KOREA_TIME).strftime("%Y-%m-%dT%H:%M")
        if plans[0].sleep_at:
            values["sleep_at"] = plans[0].sleep_at.astimezone(KOREA_TIME).strftime("%Y-%m-%dT%H:%M")
        if plans[0].diaper_at:
            values["diaper_at"] = plans[0].diaper_at.astimezone(KOREA_TIME).strftime("%Y-%m-%dT%H:%M")
    return render(request, "momcare/baby_plan.html", {"values": values, "error": error})
