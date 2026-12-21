# render: HTML 파일에 데이터를 전달하고 화면을 출력하는 함수
from django.shortcuts import render
from community.models import CommunityPost


# 메인페이지 요청 처리 함수
def index(request):

    # CommunityPost 테이블에서 게시글 조회
    # order_by('-id'): 게시글 번호가 큰 순서대로 정렬
    # [:2]: 조회한 게시글 중 최근 게시글 2개만 가져오기
    posts = CommunityPost.objects.order_by('-id')[:2]

    return render(request, 'index.html', {'posts': posts})