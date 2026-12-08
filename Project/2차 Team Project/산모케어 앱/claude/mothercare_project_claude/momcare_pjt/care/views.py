# momcare_pjt/care/views.py : 화면 처리 함수 모음
import os
import pandas as pd
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.conf import settings
from .models import Post, Comment, CheckResult, ChatLog
from . import checks

# 추가: CSV 파일이 들어있는 폴더 경로
DATA_DIR = os.path.join(settings.BASE_DIR, 'care', 'data')

# 추가: 사용할 OpenAI 모델 이름 (사용 가능 여부는 확인 필요)
MODEL_NAME = 'gpt-4o-mini'


def read_data(filename):
    # 추가: 판다스로 CSV를 읽고 빈 칸을 빈 글자로 바꿈
    path = os.path.join(DATA_DIR, filename)
    df = pd.read_csv(path, encoding='utf-8')
    df = df.fillna('')
    return df


def index(request):
    return render(request, 'care/index.html')


# ---------- AI 육아질문상담 ----------
def chat(request):
    logs = ChatLog.objects.order_by('-id')[:5]
    return render(request, 'care/chat.html', {'logs': logs})


def chat_api(request):
    # 추가: 자바스크립트($.ajax)가 호출하는 주소, 결과를 JSON으로 돌려줌
    if request.method != 'POST':
        return JsonResponse({'answer': '잘못된 요청입니다.'})

    question = request.POST.get('question', '').strip()
    if question == '':
        return JsonResponse({'answer': '질문을 입력해 주세요.'})

    # 응급 단어가 있으면 안내 문구를 먼저 붙임
    warning = ''
    words = ['119', '응급', '경련', '의식', '출혈', '숨', '자해', '죽고']
    for w in words:
        if w in question:
            warning = '[안내] 응급 상황이면 지금 바로 119에 연락하세요.\n\n'
            break

    api_key = os.environ.get('OPENAI_API_KEY')
    if api_key is None:
        return JsonResponse({'answer': 'OpenAI 키가 설정되지 않았습니다. 환경변수 OPENAI_API_KEY를 설정하세요.'})

    try:
        from openai import OpenAI
        client = OpenAI(api_key=api_key)
        res = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {'role': 'system', 'content': '당신은 산모와 영유아 보호자를 돕는 육아 정보 도우미입니다. '
                                              '진단이나 처방은 하지 않고, 쉬운 한국어로 짧게 답합니다. '
                                              '모르는 내용은 모른다고 말하고, 위험 증상이 있으면 의료진 상담이나 119를 안내합니다.'},
                {'role': 'user', 'content': question},
            ],
        )
        answer = warning + res.choices[0].message.content
    except Exception as e:
        return JsonResponse({'answer': 'AI 응답 중 오류가 발생했습니다: ' + str(e)})

    ChatLog.objects.create(question=question, answer=answer)
    return JsonResponse({'answer': answer})


# ---------- 산모 상태 체크 ----------
def body_check(request):
    context = {
        'urgent': checks.URGENT_SYMPTOMS,
        'caution': checks.CAUTION_SYMPTOMS,
    }
    if request.method == 'POST':
        urgent_list = request.POST.getlist('urgent')
        caution_list = request.POST.getlist('caution')
        pain = request.POST.get('pain', '없음')
        score, level, msg = checks.body_result(urgent_list, caution_list, pain)
        CheckResult.objects.create(kind='body', score=score, level=level)
        context['result'] = {
            'score': score, 'level': level, 'msg': msg,
            'urgent_list': urgent_list, 'caution_list': caution_list, 'pain': pain,
        }
    return render(request, 'care/body_check.html', context)


# ---------- 산후우울 자가체크 ----------
def mind_check(request):
    questions = []
    num = 1
    for q in checks.DEPRESSION_QUESTIONS:
        questions.append({'num': num, 'text': q})
        num = num + 1
    context = {'questions': questions, 'choices': checks.DEPRESSION_CHOICES}

    if request.method == 'POST':
        answers = []
        for n in range(1, 10):
            value = request.POST.get('q' + str(n))
            if value is None:
                context['error'] = '모든 문항에 답해 주세요.'
                return render(request, 'care/mind_check.html', context)
            answers.append(int(value))
        total, level, msg, risk_self = checks.depression_result(answers)
        CheckResult.objects.create(kind='mind', score=total, level=level)
        context['result'] = {'total': total, 'level': level, 'msg': msg, 'risk_self': risk_self}
    return render(request, 'care/mind_check.html', context)


# ---------- 영양·운동 정보 ----------
def info(request):
    df = read_data('nutrition_exercise.csv')
    category = request.GET.get('category', '전체')
    if category != '전체':
        df = df[df['category'] == category]
    rows = df.to_dict('records')
    return render(request, 'care/info.html', {'rows': rows, 'category': category})


# ---------- 상담 기관 안내 ----------
def institutions(request):
    df = read_data('institutions.csv')
    rows = df.to_dict('records')
    return render(request, 'care/institutions.html', {'rows': rows})


# ---------- 야간·휴일 소아진료 안내 ----------
def pediatric(request):
    df = read_data('pediatric.csv')
    rows = df.to_dict('records')
    return render(request, 'care/pediatric.html', {'rows': rows})


# ---------- 커뮤니티 게시판 ----------
def board_list(request):
    q = request.GET.get('q', '')
    posts = Post.objects.filter(title__contains=q).order_by('-id')
    return render(request, 'care/board_list.html', {'posts': posts, 'q': q})


def board_write(request):
    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        writer = request.POST.get('writer', '').strip()
        content = request.POST.get('content', '').strip()
        if title == '' or writer == '' or content == '':
            return render(request, 'care/board_write.html', {'error': '모든 칸을 입력해 주세요.'})
        post = Post.objects.create(title=title, writer=writer, content=content)
        return redirect('board_detail', post_id=post.id)
    return render(request, 'care/board_write.html')


def board_detail(request, post_id):
    post = get_object_or_404(Post, id=post_id)
    if request.method == 'POST':
        writer = request.POST.get('writer', '').strip()
        content = request.POST.get('content', '').strip()
        if writer != '' and content != '':
            Comment.objects.create(post=post, writer=writer, content=content)
        return redirect('board_detail', post_id=post.id)
    comments = Comment.objects.filter(post=post).order_by('id')
    return render(request, 'care/board_detail.html', {'post': post, 'comments': comments})
