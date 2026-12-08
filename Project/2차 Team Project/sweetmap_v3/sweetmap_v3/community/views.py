from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.http import HttpResponseForbidden
from .models import Post, Comment

CATEGORIES=['과일 구매 후기','산지 추천','과일 정보 공유','질문']

def signup(request):
    form=UserCreationForm(request.POST or None)
    if request.method=='POST' and form.is_valid():
        login(request,form.save())
        return redirect('/')
    return render(request,'account.html',{'form':form,'heading':'회원가입'})

def signin(request):
    form=AuthenticationForm(request,data=request.POST or None)
    if request.method=='POST' and form.is_valid():
        login(request,form.get_user())
        return redirect('/')
    return render(request,'account.html',{'form':form,'heading':'로그인'})

@require_POST
def signout(request):
    logout(request)
    return redirect('/')

def listing(request):
    posts=Post.objects.all().order_by('-id')
    q=request.GET.get('q','')
    category=request.GET.get('category','')
    if category in CATEGORIES: posts=posts.filter(category=category)
    if q:
        if request.GET.get('field')=='content': posts=posts.filter(content__icontains=q)
        else: posts=posts.filter(title__icontains=q)
    return render(request,'community.html',{'posts':posts,'categories':CATEGORIES,'q':q,'category':category})

def detail(request,pk):
    post=get_object_or_404(Post,pk=pk)
    return render(request,'detail.html',{'post':post,'comments':post.comment_set.all()})

@login_required
def edit(request,pk=None):
    post=get_object_or_404(Post,pk=pk) if pk else None
    if post and post.author!=request.user: return HttpResponseForbidden()
    error=''
    if request.method=='POST':
        title=request.POST.get('title','').strip(); content=request.POST.get('content','').strip(); category=request.POST.get('category','')
        if title and len(title)<=150 and content and category in CATEGORIES:
            if post:
                post.title=title; post.content=content; post.category=category; post.save()
            else: post=Post.objects.create(author=request.user,title=title,content=content,category=category)
            return redirect('detail',pk=post.pk)
        error='제목, 내용, 분류를 확인하세요.'
    return render(request,'edit.html',{'post':post,'categories':CATEGORIES,'error':error})

@login_required
@require_POST
def delete(request,pk):
    post=get_object_or_404(Post,pk=pk)
    if post.author!=request.user: return HttpResponseForbidden()
    post.delete(); return redirect('community')

@login_required
@require_POST
def comment_add(request,pk):
    post=get_object_or_404(Post,pk=pk)
    content=request.POST.get('content','').strip()
    if content: Comment.objects.create(post=post,author=request.user,content=content)
    return redirect('detail',pk=pk)

@login_required
@require_POST
def comment_change(request,pk):
    comment=get_object_or_404(Comment,pk=pk)
    if comment.author!=request.user: return HttpResponseForbidden()
    post_id=comment.post_id
    if request.POST.get('action')=='delete': comment.delete()
    else:
        content=request.POST.get('content','').strip()
        if content: comment.content=content; comment.save()
    return redirect('detail',pk=post_id)
