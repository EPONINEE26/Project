from django.shortcuts import render
from momcare.models import Growth, Album, Food, Schedule, Status, Plan, Inquiry, FamilyNote
from momcare.models import Topic, Reply


def home(request):
    return render(request, 'momcare/home.html')


def care(request):
    id = request.session.get('session_id')
    records = Growth.objects.filter(member_id=id).order_by('-id')[:1]
    return render(request, 'momcare/care.html', {'records': records})


def mood(request):
    if request.method == 'POST':
        return render(request, 'momcare/mood.html', {'submitted': 1})
    return render(request, 'momcare/mood.html')


def board(request):
    if request.method == 'POST' and request.session.get('session_id'):
        title = request.POST.get('title', '').strip()
        body = request.POST.get('body', '').strip()
        if title and body and len(title) <= 100:
            Topic.objects.create(member_id=request.session['session_id'], title=title, body=body)
    topics = Topic.objects.all().order_by('-id')
    return render(request, 'momcare/board.html', {'topics': topics})


def post_detail(request, pk):
    topics = Topic.objects.filter(pk=pk)[:1]
    id = request.session.get('session_id')
    if topics and id and request.method == 'POST':
        action = request.POST.get('action')
        if action == 'delete':
            Topic.objects.filter(pk=pk, member_id=id).delete()
            return board_page(request)
        if action == 'edit':
            title = request.POST.get('title', '').strip()
            body = request.POST.get('body', '').strip()
            if title and body and len(title) <= 100:
                Topic.objects.filter(pk=pk, member_id=id).update(title=title, body=body)
                topics = Topic.objects.filter(pk=pk)[:1]
        if action == 'reply':
            body = request.POST.get('body', '').strip()
            if body:
                Reply.objects.create(member_id=id, topic_id=pk, body=body)
    replies = Reply.objects.filter(topic_id=pk).order_by('id')
    return render(request, 'momcare/post.html', {'topics': topics, 'replies': replies})


def board_page(request):
    topics = Topic.objects.all().order_by('-id')
    return render(request, 'momcare/board.html', {'topics': topics})


def articles(request):
    return render(request, 'momcare/articles.html')


def support(request):
    return render(request, 'momcare/support.html')


def clinics(request):
    return render(request, 'momcare/clinics.html')


def chat(request):
    return render(request, 'momcare/chat.html')


def customer_center(request):
    return render(request, 'momcare/help.html')


def growth(request):
    id = request.session.get('session_id')
    if not id:
        return render(request, 'member/login.html')
    if request.method == 'POST':
        day = request.POST.get('day', '')[:200]
        feeding = request.POST.get('feeding', '')[:200]
        sleep = request.POST.get('sleep', '')[:200]
        diaper = request.POST.get('diaper', '')[:200]
        note = request.POST.get('note', '')[:200]
        if day or feeding or sleep or diaper or note:
            Growth.objects.create(member_id=id, day=day, feeding=feeding, sleep=sleep, diaper=diaper, note=note)
    rows = Growth.objects.filter(member_id=id).order_by('-id')
    return render(request, 'momcare/growth.html', {'rows': rows})


def photos(request):
    id = request.session.get('session_id')
    if not id:
        return render(request, 'member/login.html')
    if request.method == 'POST':
        day = request.POST.get('day', '')[:200]
        title = request.POST.get('title', '')[:200]
        note = request.POST.get('note', '')[:200]
        if day or title or note:
            Album.objects.create(member_id=id, day=day, title=title, note=note)
    rows = Album.objects.filter(member_id=id).order_by('-id')
    return render(request, 'momcare/photos.html', {'rows': rows})


def foods(request):
    id = request.session.get('session_id')
    if not id:
        return render(request, 'member/login.html')
    if request.method == 'POST':
        day = request.POST.get('day', '')[:200]
        food = request.POST.get('food', '')[:200]
        reaction = request.POST.get('reaction', '')[:200]
        if day or food or reaction:
            Food.objects.create(member_id=id, day=day, food=food, reaction=reaction)
    rows = Food.objects.filter(member_id=id).order_by('-id')
    return render(request, 'momcare/foods.html', {'rows': rows})


def checklist(request):
    id = request.session.get('session_id')
    if not id:
        return render(request, 'member/login.html')
    if request.method == 'POST':
        day = request.POST.get('day', '')[:200]
        title = request.POST.get('title', '')[:200]
        note = request.POST.get('note', '')[:200]
        if day or title or note:
            Schedule.objects.create(member_id=id, day=day, title=title, note=note)
    rows = Schedule.objects.filter(member_id=id).order_by('-id')
    return render(request, 'momcare/checklist.html', {'rows': rows})


def status(request):
    id = request.session.get('session_id')
    if not id:
        return render(request, 'member/login.html')
    if request.method == 'POST':
        day = request.POST.get('day', '')[:200]
        sleep = request.POST.get('sleep', '')[:200]
        mood = request.POST.get('mood', '')[:200]
        note = request.POST.get('note', '')[:200]
        if day or sleep or mood or note:
            Status.objects.create(member_id=id, day=day, sleep=sleep, mood=mood, note=note)
    rows = Status.objects.filter(member_id=id).order_by('-id')
    return render(request, 'momcare/status.html', {'rows': rows})


def baby_plan(request):
    id = request.session.get('session_id')
    if not id:
        return render(request, 'member/login.html')
    if request.method == 'POST':
        feeding = request.POST.get('feeding', '')[:200]
        sleep = request.POST.get('sleep', '')[:200]
        diaper = request.POST.get('diaper', '')[:200]
        if feeding or sleep or diaper:
            Plan.objects.create(member_id=id, feeding=feeding, sleep=sleep, diaper=diaper)
    rows = Plan.objects.filter(member_id=id).order_by('-id')
    return render(request, 'momcare/baby_plan.html', {'rows': rows})


def inquiries(request):
    id = request.session.get('session_id')
    if not id:
        return render(request, 'member/login.html')
    if request.method == 'POST':
        title = request.POST.get('title', '')[:200]
        body = request.POST.get('body', '')[:200]
        if title or body:
            Inquiry.objects.create(member_id=id, title=title, body=body)
    rows = Inquiry.objects.filter(member_id=id).order_by('-id')
    return render(request, 'momcare/inquiries.html', {'rows': rows})


def family(request):
    id = request.session.get('session_id')
    if not id:
        return render(request, 'member/login.html')
    if request.method == 'POST':
        title = request.POST.get('title', '')[:200]
        note = request.POST.get('note', '')[:200]
        if title or note:
            FamilyNote.objects.create(member_id=id, title=title, note=note)
    rows = FamilyNote.objects.filter(member_id=id).order_by('-id')
    return render(request, 'momcare/family.html', {'rows': rows})
