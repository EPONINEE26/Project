from urllib.parse import urlencode

from django.db.models import Q
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST
from .models import BabyObservation, CommunityComment, CommunityPost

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
