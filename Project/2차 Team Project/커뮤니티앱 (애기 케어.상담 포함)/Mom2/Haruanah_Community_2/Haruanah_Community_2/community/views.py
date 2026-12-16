from urllib.parse import urlencode

from django.db.models import Q
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST
from .models import BabyObservation, CommunityComment, CommunityPost

import json
import re
from pathlib import Path

from django.http import JsonResponse
from .faq_content import FAQ_CATEGORIES, FAQ_ITEMS

def community(request):
    return community_home(request)

def care_support(request):
    return render(request, 'care/support.html')

def care_clinics(request):
    return render(request, 'care/clinics.html')

def care_faq(request):
    # 분류와 검색어는 GET으로 받아 주소를 다시 열어도 검색 조건을 유지합니다.
    section = "chat" if request.GET.get("section") == "chat" else "faq"
    category = request.GET.get("category", "")
    if category not in FAQ_CATEGORIES:
        category = ""
    query = request.GET.get("q", "").strip()[:100]
    terms = query.casefold().split()
    entries = []
    for item in FAQ_ITEMS:
        if category and item["category"] != category:
            continue
        label = FAQ_CATEGORIES[item["category"]]
        searchable = " ".join([label, item["question"], item["answer"], *item["keywords"]]).casefold()
        if all(term in searchable for term in terms):
            entries.append({**item, "category_label": label, "url": reverse(item["route"])})
    # [추가] 검색어가 있으면 안내 자료(JSON)에서 키워드를 찾아 간단 설명과 링크를 보여줍니다.
    if query:
        # [추가] 검색어에서 공백과 기호를 지움. 예: "열이 많이 나요!" -> "열이많이나요"
        text = re.sub(r"[^가-힣a-z0-9]", "", query.casefold())
        with Path(__file__).with_name("parenting_knowledge_db.json").open(encoding="utf-8") as source:
            knowledge = json.load(source)
        found_entries = []
        for topic, item in knowledge.items():
            # [추가] 분류를 선택했으면 그 분류의 자료만 확인
            group = item.get("category", topic)
            if category and group != category:
                continue
            found = False
            # [추가] faq_keywords가 있으면 그것을, 없으면 keywords를 사용
            for keyword in item.get("faq_keywords", item["keywords"]):
                key = re.sub(r"[^가-힣a-z0-9]", "", keyword.casefold())
                # [추가] 한 글자 키워드(열, 말)는 다른 단어와 겹치므로 제외
                if len(key) >= 2 and key in text:
                    found = True
            if found:
                found_entries.append({
                    "category_label": FAQ_CATEGORIES.get(group, "이유식"),
                    "question": item["title"],
                    "answer": item["summary"],
                    "url": item.get("faq_url", item["url"]),
                    "link_title": "자료 링크 열기",
                    "from_json": True,  # [추가] 화면에서 답변을 펼쳐 보여주기 위한 표시
                })
        # [추가] JSON에서 찾은 것이 있으면 그 결과를 보여주고, 없으면 원본 검색 결과를 유지
        if found_entries:
            entries = found_entries
    return render(request, "care/faq.html", {
        "section": section, "query": query, "category": category,
        "categories": FAQ_CATEGORIES, "entries": entries,
    })


@require_POST
def ai_counsel_chat(request):
    # 이전 화면의 JSON 요청과 새 화면의 폼 요청을 모두 받습니다.
    if request.content_type == "application/json":
        try:
            history = json.loads(request.body)["history"]
            question = history[-1]["content"]
        except (ValueError, KeyError, IndexError, TypeError):
            question = ""
    else:
        question = request.POST.get("question", "")
    if not isinstance(question, str) or not question.strip() or len(question.strip()) > 200:
        return JsonResponse({"reply": "질문을 1~200자로 입력해 주세요."}, status=400)

    # 입력과 등록 키워드의 공백·구두점 차이를 없애고,
    # 양육 상담 / 육아 상담처럼 자주 쓰는 표현을 등록 키워드에 연결합니다.
    question = re.sub(r"[^가-힣a-z0-9]", "", question.casefold())
    aliases = {
        "부모상담": ("육아상담", "부모교육"),
        "장난감대여": ("장난감빌리기", "장난감빌려주는곳"),
        "야간": ("밤진료", "야간진료", "늦은시간"),
        "휴일": ("공휴일", "일요일"),
        "열": ("발열", "열나요", "고열"),
        "영유아검진": ("아기검진", "영유아건강검진", "건강검진"),
        "선별검사": ("발달검사",),
        "이유식": ("이유식처음", "이유식언제"),
    }
    with Path(__file__).with_name("parenting_knowledge_db.json").open(encoding="utf-8") as source:
        knowledge = json.load(source)

    best_topic, best_item, best_score = "", None, (0, 0)
    for topic, item in knowledge.items():
        matches = []
        for keyword in item["keywords"]:
            key = re.sub(r"[^가-힣a-z0-9]", "", keyword.casefold())
            # 한 키워드의 여러 유사어가 겹쳐도 한 번만 점수에 반영합니다.
            length = max((len(term) for term in (key, *aliases.get(key, ()))
                          if term and term in question), default=0)
            if length:
                matches.append(length)
        score = (max(matches, default=0), sum(matches))
        if score > best_score:
            best_topic, best_item, best_score = topic, item, score
    if best_item is None:
        return JsonResponse({
            "reply": "일치하는 안내 자료가 없습니다. 자주 묻는 질문에서 다른 검색어를 사용해 보세요.",
            "topic": "unknown", "source": "",
            "link_title": "자주 묻는 질문", "link_url": reverse("community:care_faq"),
        })
    return JsonResponse({
        "topic": best_topic,
        "title": best_item["title"],
        "reply": best_item["summary"],
        "guide": best_item["guide"],
        "source": best_item["source"],
        "link_title": "자료 출처 열기",
        "link_url": best_item["url"],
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
