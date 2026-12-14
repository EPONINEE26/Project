from urllib.parse import urlencode

from django.db.models import Q
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST
from .models import BabyObservation, CommunityComment, CommunityPost

import os
import json
from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from openai import OpenAI
import urllib.request

def community(request):
    return community_home(request)

def care_support(request):
    return render(request, 'care/support.html')

def care_clinics(request):
    return render(request, 'care/clinics.html')

def care_faq(request):
    if request.method == 'POST':
        # 질문 입력란으로 받은 글에서 안내할 주제 선택
        question = request.POST.get('question')
        if question and ('병원' in question or '야간' in question or '휴일' in question):
            context = {'topic': 'clinics'}
        elif question and ('발달' in question or '검진' in question):
            context = {'topic': 'development'}
        elif question and ('상담' in question or '지원' in question):
            context = {'topic': 'support'}
        else:
            context = {'topic': 'unknown'}
        return render(request, 'care/faq.html', context)
    return render(request, 'care/faq.html')

# OpenAI 클라이언트 설정
API_KEY = os.getenv("OPENAI_API_KEY", "여기에_OPENAI_API_KEY_입력")
ONLY_USE_DB = False

# views.py와 같은 폴더에 있는 parenting_knowledge_db.json 불러오기
DB_PATH = os.path.join(os.path.dirname(__file__), "parenting_knowledge_db.json")
with open(DB_PATH, "r", encoding="utf-8") as f:
    KNOWLEDGE_DB = json.load(f)

# 1. 기존 AI 상담 화면(care/faq.html)을 열어주는 함수
def care_faq(request):
    return render(request, 'care/faq.html')


# 화면에서 '2. 자료 찾기' 또는 '추가 질문' 버튼을 눌렀을 때 실행되는 함수
@require_POST
def ai_counsel_chat(request):
    try:
        # 1. 웹 화면(HTML)에서 보낸 대화 기록 목록을 파이썬 딕셔너리로 읽어옴
        data = json.loads(request.body)
        history = data["history"]
        
        # 2. 대화 기록 중에서 사용자가 방금 입력한 가장 마지막 질문만 꺼냄
        question = history[-1]["content"]

        # 3. 우리 사이트 공식 자료 4가지와 매칭되는지 확인 (출처 & 링크 연결용 기본값 초기화)
        topic = "unknown"
        source = ""
        link_title = ""
        link_url = ""
        guide_info = ""

        # [주제 1] 야간·휴일 소아진료 관련 단어가 질문에 포함되어 있을 때
        if any(w in question for w in ["병원", "야간", "휴일", "열", "감기", "기침", "구토", "설사", "아파", "응급"]):
            topic = "clinics"
            guide_info = "평일 야간이나 주말·공휴일에는 응급실 대신 '달빛어린이병원'을 이용할 수 있습니다. (3개월 미만 영아 고열·경련 시 즉시 응급실 방문)"
            source = "국립중앙의료원 달빛어린이병원 안내 및 응급의료포털 E-Gen"
            link_title = "야간·휴일 소아진료 안내"
            link_url = "https://nmc.or.kr"

        # [주제 2] 영유아 발달 체크 및 건강검진 관련 단어가 질문에 포함되어 있을 때
        elif any(w in question for w in ["발달", "검진", "영유아검진", "말", "느림", "뒤집기", "걷기", "구강"]):
            topic = "development"
            guide_info = "생후 14일부터 71개월까지 총 8차례 무료 영유아 건강검진과 발달선별검사를 받을 수 있습니다."
            source = "국민건강보험공단 및 중앙육아종합지원센터"
            link_title = "발달 체크와 검진 안내"
            link_url = "https://childcare.go.kr"

        # [주제 3] 육아 지원 및 부모 상담 관련 단어가 질문에 포함되어 있을 때
        elif any(w in question for w in ["상담", "지원", "보육", "시간제", "장난감", "훈육", "스트레스"]):
            topic = "support"
            guide_info = "시·군·구 육아종합지원센터에서 무료 양육상담, 시간제보육, 장난감 대여를 지원합니다."
            source = "중앙육아종합지원센터 및 아이사랑 포털"
            link_title = "육아 지원과 부모 상담 안내"
            link_url = "https://childcare.go.kr"

        # [주제 4] 이유식 시작 및 주의사항 관련 단어가 질문에 포함되어 있을 때
        elif any(w in question for w in ["이유식", "쌀미음", "알레르기", "꿀", "수유", "분유"]):
            topic = "weaning"
            guide_info = "이유식은 보통 생후 6개월경 쌀미음부터 시작하며, 만 1세 미만 영아에게는 꿀을 절대 먹이지 마세요."
            source = "질병관리청 국가건강정보포털"
            link_title = "이유식 시작 시기와 주의사항"
            link_url = "https://kdca.go.kr"

        # 4. AI에게 전달할 역할 지시문(시스템 프롬프트) 작성
        system_msg = f"당신은 친절한 한국어 육아 상담 AI입니다. 참고기준: [{guide_info}]. 부모의 질문과 이전 대화 맥락을 이어서 3문장 이내로 따뜻하고 정확하게 상담해 주세요."
        
        # 5. AI 서버로 보낼 데이터(지시문 + 지금까지 나눈 대화 내역)를 JSON 바이트로 포장
        payload = json.dumps({
            "messages": [{"role": "system", "content": system_msg}] + history,
            "model": "openai"
        }).encode("utf-8")

        # 파이썬 기본 인터넷 통신 도구(urllib.request)로 외부 서버에 보낼 요청서(req)를 만드는 코드
        req = urllib.request.Request(
            "https://" + "text.pollinations.ai",  # 질문을 보낼 외부 AI 서버 주소
            data=payload,                         # 서버에 전달할 실제 질문 데이터
            headers={                             # 서버가 요청을 정상 처리하도록 돕는 안내 정보
                "Content-Type": "application/json", # - 보내는 데이터가 JSON 형식임을 알림
                "User-Agent": "Mozilla/5.0"         # - 일반 웹 브라우저 접속으로 표시해 차단 방지
            },
            method="POST"                         
)

        # 8. AI 서버에 요청을 보내고 최대 15초 동안 응답을 기다려 텍스트 답변을 받아옴
        with urllib.request.urlopen(req, timeout=15) as res:
            ai_reply = res.read().decode("utf-8")

        # 9. 받아온 AI 답변과 매칭된 공식 출처·링크를 웹 화면(HTML)으로 전달
        return JsonResponse({
            "topic": topic,
            "reply": ai_reply,
            "source": source,
            "link_title": link_title,
            "link_url": link_url
        })

    except Exception as e:
        # 10. 네트워크 지연이나 서버 오류 발생 시 프로그램이 멈추지 않고 안내 메시지 출력
        return JsonResponse({
            "topic": "unknown",
            "reply": f"일시적인 통신 지연이 발생했습니다. 다시 한 번 질문해 주세요. ({str(e)})",
            "source": "",
            "link_title": "",
            "link_url": ""
        })


def care_development(request):
    if request.method == 'POST':
        # 제출한 월령대와 관찰 영역만 화면에 표시
        age = request.POST.get('age')
        area = request.POST.get('area')
        if age not in ['0~5개월', '6~11개월', '12~23개월', '24개월 이상']:
            return render(request, 'care/development.html', {'error': True})
        if area not in ['움직임', '소통', '놀이']:
            return render(request, 'care/development.html', {'error': True})
        context = {'age': age, 'area': area}
        return render(request, 'care/development.html', context)
    return render(request, 'care/development.html')

def care_status(request):
    # 로그인한 회원에게만 관찰 메모를 저장하고 보여줌
    if not request.user.is_authenticated:
        return redirect('/accounts/login/?next=/community/status/')

    observation = ''
    error = ''
    if request.method == 'POST':
        # HTML 입력칸의 내용을 읽고 빈칸과 글자 수를 검사
        observation = request.POST.get('observation', '').strip()
        if not observation:
            error = '관찰 내용을 입력해 주세요.'
        elif len(observation) > 300:
            error = '관찰 내용은 300자 이내로 입력해 주세요.'
        else:
            # 작성자는 서버에서 확인한 로그인 회원으로 지정
            BabyObservation.objects.create(author=request.user, body=observation)
            # 저장 뒤에는 조회 화면으로 이동해 새로고침해도 다시 저장되지 않음
            return redirect('community:care_status')

    # 로그인한 회원이 작성한 메모만 최신순으로 조회
    notes = BabyObservation.objects.filter(author=request.user).order_by('-created_at', '-id')
    return render(request, 'care/status.html', {
        'observation': observation,
        'error': error,
        'notes': notes,
    })

@require_POST # 확인'이나 '전송' 버튼을 눌러서 데이터를 보낼 때만 문을 열어주겠다"는 뜻
def care_status_delete(request, note_id):
    # 삭제 요청에서도 로그인 여부를 확인
    if not request.user.is_authenticated:
         return redirect('/accounts/login/?next=/community/status/')

    # 메모 번호와 작성자가 모두 일치할 때만 한 건을 삭제
    note = get_object_or_404(BabyObservation, pk=note_id, author=request.user)
    note.delete()
    return redirect('community:care_status')


CATEGORIES = ['고민상담', '육아일상', '추천·후기', '동네소통']
SEARCH_FIELDS = {'title': '제목', 'body': '내용', 'all': '제목 + 내용'}

def community_home(request):
    # GET 주소에서 분류, 검색어와 검색 범위를 읽음
    category = request.GET.get('category', '')

    # 네 게시판 주제를 직접 요청하면 로그인 여부를 서버에서 검사합니다.
    # next는 현재 주소와 분류를 담아 로그인 성공 후 해당 목록으로 돌아갑니다.
    if category in CATEGORIES and not request.user.is_authenticated:
        login_url = reverse('login')
        next_query = urlencode({'next': request.get_full_path()})
        return redirect(f'{login_url}?{next_query}')

    query = request.GET.get('q', '').strip()
    search_field = request.GET.get('search_field', 'title')
    if search_field not in SEARCH_FIELDS:
        search_field = 'title'
    mine = request.GET.get('mine') == '1' and request.user.is_authenticated

    # 최근에 등록한 글을 위에 놓고 조건이 있으면 목록을 좁힘
    posts = CommunityPost.objects.order_by('-id')
    if category in CATEGORIES:
        posts = posts.filter(category=category)
    if query:
        if search_field == 'body':
            posts = posts.filter(body__icontains=query)
        elif search_field == 'all':
            # 검색어가 제목과 본문 중 한 곳에라도 들어 있는 글을 찾음
            posts = posts.filter(Q(title__icontains=query) | Q(body__icontains=query))
        else:
            posts = posts.filter(title__icontains=query)
    if mine:
        posts = posts.filter(author=request.user)

    context = {'categories': CATEGORIES, 'category': category,
               'query': query, 'search_field': search_field, 'search_fields': SEARCH_FIELDS,
               'search_label': SEARCH_FIELDS[search_field], 'posts': posts, 'mine': mine}
    return render(request, 'community/community.html', context)

def community_write(request):
    # 로그인한 회원이 작성한 글만 저장
    if not request.user.is_authenticated:
        return redirect('/accounts/login/?next=/community/write/')

    if request.method == 'POST':
        category = request.POST.get('category')
        title = request.POST.get('title', '').strip()
        body = request.POST.get('body', '').strip()

        if category in CATEGORIES and title and body and len(title) <= 100 and len(body) <= 5000:
            post = CommunityPost.objects.create(
                author=request.user, category=category, title=title, body=body
            )
            return redirect('community:community_post', pk=post.pk)

        # 검증에 실패해도 수정할 수 있도록 입력한 내용을 다시 전달
        context = {'categories': CATEGORIES, 'error': '분류, 제목, 본문을 확인해 주세요.',
                   'submitted_category': category, 'submitted_title': title, 'submitted_body': body}
        return render(request, 'community/write.html', context)

    return render(request, 'community/write.html', {'categories': CATEGORIES})

def community_post(request, pk):
    # 글 번호로 게시글을 찾아 본문과 댓글을 보여줌
    post = CommunityPost.objects.filter(id=pk).first()
    if not post:
        return render(request, 'community/post.html', status=404)

    error = ''
    body = ''
    if request.method == 'POST':
        if not request.user.is_authenticated:
            return redirect(f'/accounts/login/?next=/community/post/{pk}/')
        body = request.POST.get('body', '').strip()
        if body and len(body) <= 300:
            CommunityComment.objects.create(post=post, author=request.user, body=body)
            return redirect('community:community_post', pk=pk)
        error = '댓글을 1자 이상 300자 이내로 입력해 주세요.'

    context = {'post': post, 'comments': CommunityComment.objects.filter(post=post).order_by('id'),
               'comment_error': error, 'submitted_comment': body}
    return render(request, 'community/post.html', context)

@require_POST
def community_comment_delete(request, pk, comment_id):
    if not request.user.is_authenticated:
        return redirect(f'/accounts/login/?next=/community/post/{pk}/')

    # 로그인 회원이 댓글 작성자 또는 게시글 작성자인 경우에만 조회.
    comment = get_object_or_404(
        CommunityComment,
        Q(author=request.user) | Q(post__author=request.user),
        pk=comment_id,
        post_id=pk,
    )
    comment.delete()
    return redirect('community:community_post', pk=pk)


@require_POST
def community_post_delete(request, pk):
    # 글 작성자 본인에게만 글 전체 삭제 권한 부여
    if not request.user.is_authenticated:
        return redirect(f'/accounts/login/?next=/community/post/{pk}/')

    post = get_object_or_404(CommunityPost, pk=pk, author=request.user)
    try:
        # 댓글이 남아 있으면 models.PROTECT가 글 전체 삭제를 막습니다.
        post.delete()
    except ProtectedError:
        return render(request, 'community/post.html', {
            'post': post,
            'comments': CommunityComment.objects.filter(post=post).order_by('id'),
            'post_delete_error': '댓글이 남아 있어 게시글을 삭제할 수 없습니다.',
        }, status=409)

    return redirect('community:community')
