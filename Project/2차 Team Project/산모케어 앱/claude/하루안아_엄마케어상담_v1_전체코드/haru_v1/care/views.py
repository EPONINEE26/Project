# haru/care/views.py : 엄마케어·상담 앱 화면 처리
import os
from pathlib import Path

import pandas as pd                       # 판다스: CSV 읽기
from dotenv import load_dotenv            # .env 파일 읽기 (수업에서 배운 방식)
from openai import OpenAI                 # OpenAI 연결
from django.shortcuts import render, redirect

from .models import Member, MomRecord
from . import checks

# 추가: 프로젝트 폴더 위치 (settings.py와 같은 방식)
BASE_DIR = Path(__file__).resolve().parent.parent

MOODS = ['좋음', '보통', '힘듦']
EMERGENCY_WORDS = ['119', '응급', '경련', '의식', '출혈', '숨', '자해']
MOONLIGHT_URL = 'https://www.e-gen.or.kr/moonlight/main.do'   # 달빛어린이병원 누리집 (정부 보도자료에서 확인한 주소)


def read_data(filename):
    # 추가: 판다스로 CSV를 읽고 빈 칸을 빈 글자로 바꾼 뒤, 한 줄씩 사전으로 된 목록으로 돌려줌
    df = pd.read_csv(BASE_DIR / 'care' / 'data' / filename, encoding='utf-8')
    df = df.fillna('')
    return df.to_dict('records')


def index(request):
    # 추가: 홈 화면의 '내 상태' 카드에 보여줄 가장 최근 기록 (로그인한 사람의 기록만)
    latest = None
    uid = request.session.get('uid')
    if uid is not None:
        rows = MomRecord.objects.filter(uid=uid).order_by('-date')
        if len(rows) > 0:
            latest = rows[0]
    return render(request, 'care/index.html', {'active': 'index', 'latest': latest})


def my(request):
    # 추가: 내 정보 화면 (로그인 상태에 따라 화면이 달라짐)
    return render(request, 'care/my.html', {'active': 'my'})


# ---------- 회원 (회원가입 / 로그인 / 로그아웃) : 세션에 회원 번호를 저장하는 방식 ----------
def signup(request):
    error = ''
    if request.method == 'POST':
        username = request.POST.get('username', '')
        password = request.POST.get('password', '')
        password2 = request.POST.get('password2', '')
        same = Member.objects.filter(username=username)       # 같은 아이디가 있는지 조회
        if username == '' or password == '':
            error = '아이디와 비밀번호를 입력해 주세요.'
        elif password != password2:
            error = '비밀번호가 서로 달라요.'
        elif len(same) > 0:
            error = '이미 사용 중인 아이디예요.'
        else:
            member = Member.objects.create(username=username, password=password)
            request.session['uid'] = member.id                # 로그인 상태 저장
            request.session['uname'] = member.username
            return redirect('care_index')
    return render(request, 'care/signup.html', {'error': error})


def login_view(request):
    error = ''
    if request.method == 'POST':
        username = request.POST.get('username', '')
        password = request.POST.get('password', '')
        rows = Member.objects.filter(username=username, password=password)
        if len(rows) == 0:
            error = '아이디 또는 비밀번호가 맞지 않아요.'
        else:
            request.session['uid'] = rows[0].id
            request.session['uname'] = rows[0].username
            return redirect('care_index')
    return render(request, 'care/login.html', {'error': error})


def logout_view(request):
    # 추가: 로그아웃은 버튼(POST)으로만 처리
    if request.method == 'POST':
        if 'uid' in request.session:
            del request.session['uid']
            del request.session['uname']
    return redirect('index')


# ---------- 산모 상태 입력 (로그인 필요) ----------
def mom_form(request):
    uid = request.session.get('uid')
    if uid is None:                      # 로그인하지 않았으면 로그인 화면으로
        return redirect('login')

    context = {'active': 'mom', 'hours': range(0, 15), 'moods': MOODS}

    if request.method == 'POST':
        date = request.POST.get('date', '')
        sleep = request.POST.get('sleep', '')
        mood = request.POST.get('mood', '')
        memo = request.POST.get('memo', '')

        if date == '' or sleep == '' or mood == '':
            context['error'] = '날짜, 수면 시간, 기분을 모두 선택해 주세요.'
            return render(request, 'care/mom_form.html', context)
        if mood not in MOODS:
            context['error'] = '기분을 다시 선택해 주세요.'
            return render(request, 'care/mom_form.html', context)

        # 추가: 같은 날짜 기록이 이미 있으면 고치고, 없으면 새로 저장 (내 회원 번호로만 조회)
        rows = MomRecord.objects.filter(uid=uid, date=date)
        if len(rows) == 0:
            MomRecord.objects.create(uid=uid, date=date, sleep_hours=int(sleep), mood=mood, memo=memo)
        else:
            rec = rows[0]
            rec.sleep_hours = int(sleep)
            rec.mood = mood
            rec.memo = memo
            rec.save()
        return redirect('care_mom_list')

    return render(request, 'care/mom_form.html', context)


# ---------- 기록 조회 (로그인 필요, 본인 기록만) ----------
def mom_list(request):
    uid = request.session.get('uid')
    if uid is None:
        return redirect('login')

    # 추가: uid=uid 조건으로 다른 사람의 기록이 보이지 않게 함, 최신 날짜가 위로
    records = MomRecord.objects.filter(uid=uid).order_by('-date')

    # 추가: 최근 기록 7개의 평균 수면 시간과 '힘듦' 횟수 계산
    total = 0
    count = 0
    hard = 0
    for r in records[:7]:
        total = total + r.sleep_hours
        count = count + 1
        if r.mood == '힘듦':
            hard = hard + 1

    avg = 0
    if count > 0:
        avg = round(total / count, 1)

    notice = ''
    if hard >= 3:
        notice = '최근 기록 중 힘든 날이 3번 이상이에요. 자가체크를 해 보거나 상담 기관 안내를 확인해 보세요. (진단이 아닌 기록 기준 안내예요)'

    total_rows = len(records)
    return render(request, 'care/mom_list.html', {
        'active': 'list', 'records': records, 'avg': avg, 'count': count, 'notice': notice, 'total_rows': total_rows})


# ---------- 산후우울 자가체크 (응답을 저장하지 않음) ----------
def mind(request):
    questions = []
    num = 1
    for q in checks.QUESTIONS:
        questions.append({'num': num, 'text': q})
        num = num + 1
    context = {'active': 'mind', 'questions': questions, 'choices': checks.CHOICES}

    if request.method == 'POST':
        answers = []
        for n in range(1, 10):
            value = request.POST.get('q' + str(n))
            if value is None:
                context['error'] = '모든 문항에 답해 주세요.'
                return render(request, 'care/mind.html', context)
            answers.append(int(value))
        # 추가: 점수만 계산해서 화면에 보여주고 DB에는 저장하지 않음
        context['result'] = checks.result(answers)
    return render(request, 'care/mind.html', context)


# ---------- 상담 기관 안내 (검색은 주소의 ?q= 값으로 처리) ----------
def orgs(request):
    q = request.GET.get('q', '')
    rows = []
    for row in read_data('orgs.csv'):
        if q in row['name'] or q in row['type'] or q in row['note']:
            rows.append(row)
    return render(request, 'care/orgs.html', {'active': 'orgs', 'rows': rows, 'q': q})


# ---------- 야간·휴일 소아진료 안내 ----------
def pedi(request):
    return render(request, 'care/pedi.html', {
        'active': 'pedi', 'rows': read_data('pediatric.csv'),
        'clinics': read_data('clinics.csv'), 'moonlight': MOONLIGHT_URL})


# ---------- AI 육아상담 (1) 주제 버튼과 기본 자료 ----------
def chat(request):
    faq = read_data('faq.csv')

    # 추가: 주제 버튼 목록 (처음 나온 주제만 담음)
    topics = []
    for row in faq:
        if row['topic'] not in topics:
            topics.append(row['topic'])

    topic = request.GET.get('topic', '')
    question = ''
    answers = []
    message = ''

    if request.method == 'POST':
        question = request.POST.get('question', '')
        for row in faq:
            if row['keyword'] in question:        # 질문 속에 키워드가 있으면 그 자료를 보여줌
                answers.append(row)
        if len(answers) == 0:
            message = '일치하는 기본 자료가 없어요. 주제 버튼을 눌러 보거나 다른 말로 적어 보세요.'
    elif topic != '':
        for row in faq:
            if row['topic'] == topic:             # 누른 주제의 자료만 보여줌
                answers.append(row)

    return render(request, 'care/chat.html', {
        'active': 'chat', 'topics': topics, 'topic': topic,
        'question': question, 'answers': answers, 'message': message})


# ---------- AI 육아상담 (2) AI에게 직접 질문 (ajax로 호출, 결과 조각을 render로 돌려줌) ----------
def chat_ai(request):
    if request.method == 'POST':
        question = request.POST.get('question', '')
        agree = request.POST.get('agree', '')
        uid = request.session.get('uid')

        if question == '':
            return render(request, 'care/ai_result.html', {'message': '질문을 적어 주세요.'})
        if uid is None:
            return render(request, 'care/ai_result.html', {'message': 'AI에게 직접 질문하려면 먼저 로그인해 주세요.'})
        if agree != 'yes':
            return render(request, 'care/ai_result.html', {'message': '질문 내용을 OpenAI로 보내는 것에 동의해야 질문할 수 있어요.'})

        # 추가: .env에서 키 읽기 (수업에서 배운 방식, 키 이름은 open_ai_key)
        load_dotenv(BASE_DIR / '.env')
        api_key = os.getenv('open_ai_key')
        if api_key is None:
            return render(request, 'care/ai_result.html', {'message': '.env 파일에서 open_ai_key를 찾을 수 없어요. 기본 자료를 이용해 주세요.'})

        warning = ''
        for w in EMERGENCY_WORDS:
            if w in question:
                warning = '응급 상황이면 지금 바로 119에 연락하세요.\n\n'

        client = OpenAI(api_key=api_key)
        response = client.chat.completions.create(
            model='gpt-5.6',   # 수업에서 사용한 모델 이름 (사용 가능 여부는 확인 필요)
            messages=[
                {'role': 'system', 'content': '당신은 산모와 영유아 보호자를 돕는 육아 정보 도우미입니다. '
                                              '진단이나 처방은 하지 않고, 쉬운 한국어로 짧게 답합니다. '
                                              '모르는 내용은 모른다고 말하고, 위험 증상은 의료진 상담이나 119를 안내합니다.'},
                {'role': 'user', 'content': question},
            ],
        )
        answer = warning + response.choices[0].message.content
        return render(request, 'care/ai_result.html', {'answer': answer})

    return redirect('care_chat')
