import uuid
from datetime import datetime, timedelta, timezone
from io import BytesIO

from PIL import Image

from django.db import IntegrityError
from django.http import HttpResponseNotAllowed, Http404, HttpResponse
from django.shortcuts import redirect, render

from momcare.record_analysis import estimate_record_count
from momcare.models import Checklist, Family, FamilyMember, FoodRecord, GrowthRecord, Photo


from momcare.session_owner import session_owner

KOREA_TIME = timezone(timedelta(hours=9))

def membership(request):
    owner = session_owner(request)
    members = FamilyMember.objects.filter(user=owner)[:1]
    if members:
        return members[0]
    return None


def family(request):
    owner = session_owner(request)
    if not owner:
        return redirect("momcare:login")
    member = membership(request)
    error = ""
    if request.method == "POST" and not member:
        # 같은 계정의 동시 가입 요청을 DB의 고유 제약으로 제한
        action = request.POST.get("action")
        if action == "create":
            name = request.POST.get("name", "").strip()
            if 1 <= len(name) <= 40:
                group = Family.objects.create(name=name, code=uuid.uuid4().hex)
                try:
                    FamilyMember.objects.create(user=owner, family=group)
                except IntegrityError:
                    group.delete()
                return redirect("momcare:family")
            error = "가족 이름을 1~40자로 입력하세요."
        elif action == "join":
            groups = Family.objects.filter(code=request.POST.get("code", "").strip())[:1]
            if groups:
                group = groups[0]
                try:
                    FamilyMember.objects.create(user=owner, family=group)
                except IntegrityError:
                    return redirect("momcare:family")
                return redirect("momcare:family")
            error = "유효한 가족 초대 코드를 입력하세요."
    members = []
    if member:
        members = FamilyMember.objects.filter(family=member.family)
    return render(request, "momcare/family.html", {"member": member, "members": members, "error": error})


def visible_records(request, model, member):
    owner = session_owner(request)
    # 가족 가입 전에 생성한 개인 기록의 공개 범위 유지
    mine = model.objects.filter(owner=owner)
    if not member:
        return mine
    shared = model.objects.filter(family=member.family)
    # 번호만 가져와 내 기록과 가족 공유 기록을 한 목록으로 조회
    ids = []
    for row in mine.values("id"):
        ids.append(row["id"])
    for row in shared.values("id"):
        ids.append(row["id"])
    return model.objects.filter(id__in=ids)


def save_record(request, kind, member):
    owner = session_owner(request)
    values = {"day": datetime.now(KOREA_TIME).strftime("%Y-%m-%d")}
    if request.method != "POST" or request.POST.get("action") != "save":
        return values, ""

    for key in ["day", "height", "weight", "sleep", "feeding", "diaper", "note", "title", "food", "observation"]:
        values[key] = request.POST.get(key, "").strip()
    try:
        day = datetime.strptime(values["day"], "%Y-%m-%d").date()
    except ValueError:
        return values, "날짜를 확인하세요."
    group = None
    if member and request.POST.get("share") == "yes":
        group = member.family

    if kind == "growth":
        numbers = {}
        for key, low, high, decimals in [("height", 0.1, 999.9, 1), ("weight", 0.01, 999.99, 2),
                                         ("sleep", 0, 24, 1), ("feeding", 0, 100, 0), ("diaper", 0, 100, 0)]:
            value = values[key]
            numbers[key] = None
            if value:
                try:
                    number = float(value)
                    if not low <= number <= high or number != round(number, decimals):
                        return values, "숫자 범위와 소수 자릿수를 확인하세요."
                    numbers[key] = number
                except ValueError:
                    return values, "숫자 형식을 확인하세요."
        if len(values["note"]) > 200:
            return values, "메모는 200자까지 입력하세요."
        if not any([number is not None for number in numbers.values()]) and not values["note"]:
            return values, "기록 항목을 하나 이상 입력하세요."
        GrowthRecord.objects.create(owner=owner, family=group, day=day, height=numbers["height"],
                                    weight=numbers["weight"], sleep=numbers["sleep"], feeding=numbers["feeding"],
                                    diaper=numbers["diaper"], note=values["note"])
    elif kind == "photo":
        photo = request.FILES.get("image")
        if not 1 <= len(values["title"]) <= 80 or not photo or photo.size > 5 * 1024 * 1024:
            return values, "제목과 5MB 이하의 사진을 선택하세요."
        data = photo.read()
        try:
            with Image.open(BytesIO(data)) as picture:
                if picture.width * picture.height > 25000000:
                    return values, "사진 크기는 2,500만 픽셀 이하로 선택하세요."
                picture.load()
                content_type = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp"}.get(picture.format)
        except (OSError, ValueError, Image.DecompressionBombError):
            return values, "사진 파일을 확인하세요."
        if not content_type:
            return values, "JPG, PNG 또는 WEBP 사진을 선택하세요."
        Photo.objects.create(owner=owner, family=group, day=day, title=values["title"], content_type=content_type, data=data)
    elif kind == "food":
        if not 1 <= len(values["food"]) <= 80 or len(values["observation"]) > 300:
            return values, "음식 이름과 관찰 내용을 확인하세요."
        FoodRecord.objects.create(owner=owner, family=group, day=day, food=values["food"], observation=values["observation"])
    elif kind == "task":
        if not 1 <= len(values["title"]) <= 100:
            return values, "할 일을 1~100자로 입력하세요."
        Checklist.objects.create(owner=owner, family=group, day=day, title=values["title"])
    return values, ""


def growth(request):
    owner = session_owner(request)
    if not owner:
        return redirect("momcare:login")
    member = membership(request)
    values, error = save_record(request, "growth", member)
    if request.method == "POST" and request.POST.get("action") == "save" and not error:
        return redirect("momcare:growth")

    # 현재 계정이 남긴 수면 기록의 통계
    records = GrowthRecord.objects.filter(owner=owner, sleep__isnull=False).order_by("-day", "-id")[:7]
    average = None
    if records:
        total = 0
        for record in records:
            total += float(record.sleep)
        average = round(total / len(records), 1)

    today = datetime.now(KOREA_TIME).date()
    start = today - timedelta(days=7)
    own_records = GrowthRecord.objects.filter(owner=owner, day__gte=start, day__lt=today)
    days = []
    for record in own_records:
        days.append(record.day.isoformat())
    linear_count = estimate_record_count(days, today)

    return render(request, "momcare/records.html", {
        "title": "성장 · 생활기록", "kind": "growth", "values": values, "error": error, "member": member,
        "owner_id": owner.pk, "items": visible_records(request, GrowthRecord, member), "average": average,
        "count": len(records),
        "linear_count": linear_count,
    })


def photos(request):
    owner = session_owner(request)
    if not owner:
        return redirect("momcare:login")
    member = membership(request)
    values, error = save_record(request, "photo", member)
    if request.method == "POST" and request.POST.get("action") == "save" and not error:
        return redirect("momcare:photos")
    return render(request, "momcare/records.html", {
        "title": "사진", "kind": "photo", "values": values, "error": error, "member": member,
        "owner_id": owner.pk, "items": visible_records(request, Photo, member).defer("data"),
    })


def photo_file(request, pk):
    owner = session_owner(request)
    if not owner:
        return redirect("momcare:login")
    items = visible_records(request, Photo, membership(request)).filter(pk=pk)[:1]
    if not items:
        raise Http404
    item = items[0]
    response = HttpResponse(bytes(item.data), content_type=item.content_type)
    response["Cache-Control"] = "private, no-store"
    response["X-Content-Type-Options"] = "nosniff"
    return response


def foods(request):
    owner = session_owner(request)
    if not owner:
        return redirect("momcare:login")
    member = membership(request)
    values, error = save_record(request, "food", member)
    if request.method == "POST" and request.POST.get("action") == "save" and not error:
        return redirect("momcare:foods")
    return render(request, "momcare/records.html", {
        "title": "이유식·알레르기", "kind": "food", "values": values, "error": error, "member": member,
        "owner_id": owner.pk, "items": visible_records(request, FoodRecord, member),
    })


def checklist(request):
    owner = session_owner(request)
    if not owner:
        return redirect("momcare:login")
    member = membership(request)
    values, error = save_record(request, "task", member)
    if request.method == "POST" and request.POST.get("action") == "save" and not error:
        return redirect("momcare:checklist")
    return render(request, "momcare/records.html", {
        "title": "일정 · 체크리스트", "kind": "task", "values": values, "error": error, "member": member,
        "owner_id": owner.pk, "items": visible_records(request, Checklist, member),
    })


def task_update(request, pk):
    owner = session_owner(request)
    if not owner:
        return redirect("momcare:login")
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    items = visible_records(request, Checklist, membership(request)).filter(pk=pk)[:1]
    if not items:
        raise Http404
    item = items[0]
    item.done = request.POST.get("done") == "yes"
    item.save(update_fields=["done"])
    return redirect("momcare:checklist")


def record_delete(request, kind, pk):
    owner = session_owner(request)
    if not owner:
        return redirect("momcare:login")
    if request.method != "POST":
        return HttpResponseNotAllowed(["POST"])
    sections = {
        "growth": (GrowthRecord, "momcare:growth"),
        "photo": (Photo, "momcare:photos"),
        "food": (FoodRecord, "momcare:foods"),
        "task": (Checklist, "momcare:checklist"),
    }
    if kind not in sections:
        raise Http404
    model, page = sections[kind]
    items = model.objects.filter(pk=pk, owner=owner)[:1]
    if not items:
        raise Http404
    item = items[0]
    item.delete()
    return redirect(page)
