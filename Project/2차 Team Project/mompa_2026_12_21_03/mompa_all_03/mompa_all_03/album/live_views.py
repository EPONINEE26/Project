"""실제 부모 앨범: 아이별 사진 저장, 목록, 달력, 상세, 다운로드 및 휴지통."""
from collections import defaultdict
from datetime import date, timedelta
from functools import wraps
from io import BytesIO
import hashlib
import uuid

from django.conf import settings
from django.core.files.base import ContentFile
from django.db import transaction
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from PIL import Image, ImageOps, UnidentifiedImageError

from child.utils import get_selected_child
from record.access import active_member_id
from .models import Photo, PhotoGroup, PhotoTag, DayMemo, FirstMoment
from . import views


def owner_route(legacy, live=None):
    @wraps(legacy)
    def route(request, *args, **kwargs):
        member = active_member_id(request)
        if not member:
            if getattr(settings, 'MOMPA_LEGACY_DEMO', False):
                return legacy(request, *args, **kwargs)
            return redirect('member:login')
        children, child = get_selected_child(request, member)
        if not child:
            return redirect('child:child_register')
        request.album_child = child
        if request.method == 'POST' and request.POST.get('selected_child_id') != str(child.pk):
            return HttpResponse('선택한 아이가 변경되었습니다. 화면을 새로 열고 다시 시도해 주세요.', status=409)
        if live:
            return live(request, *args, **kwargs)
        return page(request, 'album/pending_connection.html', {'feature': '앨범 추가 기능'})
    return route


def page(request, template, context):
    return views.render_page(request, template, {**context, 'live_album': True})


def photos(request, deleted=False):
    return Photo.objects.filter(child=request.album_child, deleted_at__isnull=not deleted).select_related('uploader', 'photo_group').prefetch_related('tags')


def by_day(request):
    days = defaultdict(list)
    for photo in photos(request).order_by('uploaded_at', 'photo_id'):
        days[timezone.localtime(photo.shown_date()).date()].append(photo)
    return days


def photo_data(photo):
    tags = {t.kind: t for t in photo.tags.all()}
    group = photo.photo_group
    return {'public_id': photo.public_id, 'no': photo.pk, 'time': timezone.localtime(photo.shown_date()).strftime('%H:%M'),
            'image_url': reverse('album:photo_image', args=[photo.public_id]), 'uploader': photo.uploader.nickname if photo.uploader else '알 수 없음',
            'is_mine': True, 'is_best': bool(group and group.best_photo_id == photo.pk),
            'is_ai_best': False, 'place': tags['place'].code if 'place' in tags else '',
            'activity': tags['activity'].code if 'activity' in tags else '',
            'place_name': tags['place'].name if 'place' in tags else '미분류',
            'activity_name': tags['activity'].name if 'activity' in tags else '미분류'}


def album_home(request):
    today = timezone.localdate()
    days = by_day(request)
    current = days.get(today, [])
    best_photo = next((p for p in current if p.photo_group and p.photo_group.best_photo_id == p.pk), current[-1] if current else None)
    if request.method == 'POST':
        selected = next((p for p in current if str(p.public_id) == request.POST.get('photo')), None)
        if selected and selected.photo_group:
            group = selected.photo_group
            group.best_photo = selected
            group.is_user_pick = True
            group.best_reason = ''
            group.save(update_fields=['best_photo','is_user_pick','best_reason'])
        return redirect('album:home')
    month_days = sorted((d for d in days if (d.year,d.month) == (today.year,today.month)), reverse=True)
    best = dict(photo_data(best_photo), date=today.strftime('%m.%d'), group_size=len(current), is_user_pick=bool(best_photo.photo_group and best_photo.photo_group.is_user_pick)) if best_photo else None
    tabs = [
        {'name':'달력','desc':'개월별로 보기','icon':'calendar','color':'blue','url':'album:calendar'},
        {'name':'장면별','desc':'장소 · 활동','icon':'scene','color':'green','url':'album:scenes'},
        {'name':'첫 순간','desc':'모아 보기','icon':'first','color':'pink','url':'album:firsts'},
        {'name':'가족 공유','desc':'별도 협의','icon':'family','color':'purple','url':'album:family'},
        {'name':'휴지통','desc':'30일 보관','icon':'trash','color':'peach','url':'album:trash'}]
    return page(request, 'album/album_home.html', {'best': best, 'best_group': [photo_data(p) for p in current],
        'stats': {'photos':len(current),'firsts':FirstMoment.objects.filter(child=request.album_child,day=today).count(),'family':1},
        'month':today.month,'month_total':sum(len(days[d]) for d in month_days),'month_days':len(month_days),'film_more':max(0,len(month_days)-6),
        'film':[{'date':d.strftime('%m.%d'),'iso':d.isoformat(),'image_url':photo_data(days[d][-1])['image_url']} for d in month_days[:6]], 'tabs':tabs})


def clean_image(file):
    if file.size > 10*1024*1024:
        raise ValueError('사진 한 장은 10MB 이하로 올려 주세요.')
    with Image.open(file) as source:
        if source.format not in ('JPEG','PNG') or source.width*source.height > 24000000:
            raise ValueError('JPG 또는 PNG 사진(2400만 픽셀 이하)을 올려 주세요.')
        img = ImageOps.exif_transpose(source).convert('RGB')
        img.thumbnail((4096,4096))
        out = BytesIO()
        # EXIF 및 GPS는 복사하지 않음
        img.save(out, format='JPEG', quality=90)
        return out.getvalue()


def upload(request):
    today = timezone.localdate()
    errors, done = [], 0
    if request.method == 'POST':
        files = request.FILES.getlist('images')
        if not files or len(files)>10:
            errors.append('사진을 1~10장 선택해 주세요.')
        else:
            for file in files:
                try:
                    data = clean_image(file)
                    digest = hashlib.sha256(data).hexdigest()
                    if Photo.objects.filter(child=request.album_child, file_hash=digest, deleted_at=None).exists():
                        errors.append('이미 등록한 사진이 있습니다.')
                        continue
                    with transaction.atomic():
                        group = PhotoGroup.objects.filter(child=request.album_child, group_date=today).first()
                        if not group:
                            group = PhotoGroup.objects.create(child=request.album_child, group_date=today)
                        photo = Photo(child=request.album_child, uploader=request.album_child.member, photo_group=group,
                                      file_hash=digest, visibility='private', review_status='checking')
                        photo.image.save(f'{uuid.uuid4().hex}.jpg', ContentFile(data), save=False)
                        photo.save()
                        if not group.best_photo_id:
                            group.best_photo=photo
                            group.save(update_fields=['best_photo'])
                    done += 1
                except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
                    errors.append('읽을 수 없거나 지원하지 않는 사진입니다.')
    return page(request,'album/photo_upload.html',{'items':[{'state':'done'} for _ in range(done)],'total':done,'done_count':done,
                  'fail_count':len(errors),'percent':100 if done else 0,'done_day':today.isoformat(),'errors':errors,
                  'is_parent':False,'need_consent':False})


def calendar(request):
    # 기존 달력 구성은 그대로, 예시 데이터만 아이별 DB 집계로 대체
    return views.album_calendar(request)


def day(request, day):
    try:
        chosen = date.fromisoformat(day)
    except ValueError:
        raise Http404
    dates = by_day(request)
    selected = dates.get(chosen)
    if not selected:
        raise Http404('해당 날짜의 사진이 없어요.')
    if request.method == 'POST':
        if 'memo' in request.POST:
            DayMemo.objects.update_or_create(child=request.album_child, day=chosen, defaults={'text':request.POST['memo'][:100], 'written_by':request.album_child.member})
        elif request.POST.get('trash'):
            ids = set(request.POST.getlist('photos'))
            photos(request).filter(pk__in=[p.pk for p in selected if str(p.public_id) in ids]).update(deleted_at=timezone.now(),deleted_by=request.album_child.member)
            return redirect('album:trash')
        elif request.POST.get('photo'):
            p = next((p for p in selected if str(p.pk)==request.POST['photo']), None)
            if p:
                for kind, choices in (('place',views.PLACES),('activity',views.ACTIVITIES)):
                    code=request.POST.get(kind)
                    if code in choices:
                        PhotoTag.objects.filter(photo=p,kind=kind).delete()
                        PhotoTag.objects.create(photo=p,kind=kind,code=code,name=choices[code],is_auto=False,edited=True)
        return redirect('album:day',day=day)
    items = [photo_data(p) for p in selected]
    current = next((p for p in items if str(p['no'])==request.GET.get('p')), items[0])
    days=sorted(dates); i=days.index(chosen)
    memo=DayMemo.objects.filter(child=request.album_child,day=chosen).first()
    return page(request,'album/album_day.html',{'day':chosen,'day_label':f'{chosen:%Y.%m.%d}','day_age':(chosen-request.album_child.birth_date).days,
        'calendar_ym':chosen.strftime('%Y-%m'),'prev_day':days[i-1] if i else None,'next_day':days[i+1] if i+1<len(days) else None,
        'memo':memo.text if memo else '', 'can_edit_memo':True,'review_count':0,'scenes':[{'code':'all','name':'전체','count':len(items)}],
        'scene':'all','photos':items,'total':len(items),'current':current,'places':views.PLACES,'activities':views.ACTIVITIES,
        'is_parent':True,'select_mode':request.GET.get('select')=='1','sides':[], **views.moment_context(request)})


def detail(request, public_id):
    p=get_object_or_404(photos(request),public_id=public_id)
    chosen=timezone.localtime(p.shown_date()).date()
    if request.method=='POST':
        if request.POST.get('trash')==str(public_id):
            p.deleted_at=timezone.now(); p.deleted_by=request.album_child.member
            p.save(update_fields=['deleted_at','deleted_by'])
            return redirect('album:trash')
        if request.POST.get('make_best')==str(public_id) and p.photo_group:
            group=p.photo_group; group.best_photo=p; group.is_user_pick=True
            group.save(update_fields=['best_photo','is_user_pick'])
        return redirect('album:photo',public_id=public_id)
    rows=[photo_data(x) for x in by_day(request)[chosen]]
    data=next(x for x in rows if x['public_id']==p.public_id); i=rows.index(data)
    return page(request,'album/photo_detail.html',{'photo':data,'day':chosen,'day_label':chosen.strftime('%Y.%m.%d'),
        'day_age':(chosen-request.album_child.birth_date).days,'index':i+1,'total':len(rows),'prev_photo':rows[i-1] if i else None,
        'next_photo':rows[i+1] if i+1<len(rows) else None,'group':rows,'group_best':next((r for r in rows if r['is_best']),rows[0]),
        'visibility':'private','is_parent':True,'can_download':True,'can_trash':True,'sides':[], **views.moment_context(request)})


def image(request, public_id, download=False):
    p=get_object_or_404(photos(request),public_id=public_id)
    try:
        response=FileResponse(p.image.open('rb'),as_attachment=download,filename=f'{public_id}.jpg',content_type='image/jpeg')
    except FileNotFoundError:
        raise Http404
    response['Cache-Control']='private, no-store'
    response['X-Content-Type-Options']='nosniff'
    return response


def download(request, public_id):
    return image(request,public_id,True)


def trash(request):
    qs=photos(request,deleted=True)
    if request.method=='POST':
        ids=set(request.POST.getlist('photo'))
        chosen=[p for p in qs if str(p.public_id) in ids]
        if request.POST.get('action')=='restore':
            qs.filter(pk__in=[p.pk for p in chosen], deleted_at__gt=timezone.now()-timedelta(days=30)).update(deleted_at=None,deleted_by=None)
        elif request.POST.get('action')=='delete':
            for p in chosen:
                p.image.delete(save=False)
                if p.thumbnail: p.thumbnail.delete(save=False)
                p.delete()
        return redirect('album:trash')
    groups=defaultdict(list)
    for p in qs:
        left=max(0,30-(timezone.now()-p.deleted_at).days)
        groups[left].append({'id':str(p.public_id),'day':timezone.localtime(p.shown_date()).date(),'time':photo_data(p)['time'],'by':p.deleted_by.nickname if p.deleted_by else '', 'is_mine':True})
    return page(request,'album/album_trash.html',{'groups':[{'left':n,'title':f'{n}일 남음','photos':rows} for n,rows in sorted(groups.items())],
        'total':qs.count(),'keep_days':30,'message':''})
