from django.shortcuts import render
from community.models import CommunityPost  # [추가] 최근 커뮤니티 글

def index(request):
    # [수정] 예전 화면(index.html) 대신 공통 화면, 최근 글 2건 전달
    # return render(request, 'index.html')
    posts = CommunityPost.objects.order_by('-id')[:2]
    return render(request, 'home/home_index.html', {'posts': posts})
