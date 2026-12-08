import json
import os
from datetime import datetime, date

import pandas as pd
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from .models import CheckIn, Comment, CommunityPost, EpdsResult, FamilyMember, GrowthLog, FoodLog, ScheduleItem, PhotoMemory


DEMO_POSTS = [
    {
        "id": "demo-1",
        "nickname": "햇살맘",
        "category": "회복",
        "title": "잠이 부족한 날, 나를 다그치지 않는 방법",
        "content": "아기가 자는 짧은 시간에 집안일보다 먼저 물 한 잔과 눈 감는 시간을 챙기고 있어요. 오늘의 목표를 작게 잡으니 마음이 조금 편해졌어요.",
        "likes": 24,
        "comments": 6,
        "created_at": "오늘 08:40",
    },
    {
        "id": "demo-2",
        "nickname": "차분한엄마",
        "category": "수유",
        "title": "수유 중 간단하게 챙겨 먹기 좋은 메뉴",
        "content": "바나나와 요거트, 견과류처럼 준비가 짧은 간식을 냉장고 앞쪽에 두고 있어요. 거창하지 않아도 오늘의 나를 돌보는 느낌입니다.",
        "likes": 18,
        "comments": 3,
        "created_at": "어제 20:12",
    },
]


INFO_CARDS = [
    {"tag": "회복 1–2주", "title": "산후 회복을 위한 작은 루틴", "body": "수분을 자주 보충하고, 통증·출혈 변화는 날짜와 함께 기록해 진료 때 보여주세요.", "color": "coral"},
    {"tag": "영양", "title": "한 끼를 완성하는 세 가지", "body": "단백질, 채소·과일, 충분한 수분을 한 번에 챙기는 방식으로 부담을 낮춰보세요.", "color": "sage"},
    {"tag": "가벼운 운동", "title": "몸이 허락하는 만큼 걷기", "body": "담당 의료진의 안내를 우선하고, 어지럽거나 통증이 커지면 멈추고 쉬어주세요.", "color": "lavender"},
    {"tag": "수면", "title": "엄마의 수면을 쪼개서 보호하기", "body": "도움을 받을 수 있다면 한 번에 긴 잠보다 교대 휴식 시간을 먼저 협의해보세요.", "color": "blue"},
]

CLINICS = [
    {"name": "서울 마음돌봄 정신건강복지센터", "type": "정신건강 상담", "area": "서울", "phone": "1577-0199", "hours": "평일 09:00–18:00", "map": "https://www.google.com/maps/search/?api=1&query=서울+정신건강복지센터"},
    {"name": "우리동네 산후회복 상담실", "type": "산모 상담", "area": "서울", "phone": "02-120", "hours": "평일 09:00–17:00", "map": "https://www.google.com/maps/search/?api=1&query=서울+산후조리원"},
    {"name": "달빛어린이병원 찾기", "type": "야간·휴일 소아진료", "area": "전국", "phone": "129", "hours": "기관별 상이", "map": "https://www.e-gen.or.kr/"},
]


def _json_body(request):
    try:
        return json.loads(request.body.decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return {}


def _safe_number(value, default=3):
    try:
        return max(1, min(5, int(value)))
    except (TypeError, ValueError):
        return default


def home(request):
    checkins = list(CheckIn.objects.values("sleep", "meal", "mood", "pain", "energy", "created_at")[:7])
    initial = {
        "checkins": [
            {**item, "created_at": item["created_at"].strftime("%m/%d") if item["created_at"] else ""}
            for item in checkins
        ],
        "info_cards": INFO_CARDS,
        "clinics": CLINICS,
        "family": list(FamilyMember.objects.values("id", "name", "relation")[:5]),
        "growth": list(GrowthLog.objects.values("weight", "height", "sleep_hours", "note", "created_at")[:5]),
        "food": list(FoodLog.objects.values("food_name", "meal_type", "allergy_checked", "reaction", "created_at")[:5]),
        "schedule": list(ScheduleItem.objects.values("id", "title", "schedule_date", "done")[:5]),
        "photos": list(PhotoMemory.objects.values("id", "title", "image_url", "note", "created_at")[:4]),
    }
    for key in ["growth", "food", "photos"]:
        for item in initial[key]:
            if item.get("created_at"):
                item["created_at"] = item["created_at"].strftime("%m/%d")
    for item in initial["schedule"]:
        item["schedule_date"] = item["schedule_date"].isoformat()
    return render(request, "index.html", {"initial_data": json.dumps(initial, ensure_ascii=False)})


def route_manifest(request):
    return JsonResponse({"routes": [{"path": "/", "title": "MomCare 홈"}]})


@csrf_exempt
@require_http_methods(["GET", "POST"])
def checkins(request):
    if request.method == "GET":
        rows = list(CheckIn.objects.values("id", "sleep", "meal", "mood", "pain", "energy", "note", "summary", "created_at")[:14])
        for row in rows:
            row["created_at"] = row["created_at"].strftime("%Y-%m-%d")
        return JsonResponse({"items": rows})

    body = _json_body(request)
    values = {key: _safe_number(body.get(key)) for key in ["sleep", "meal", "mood", "pain", "energy"]}
    wellness = round((values["sleep"] + values["meal"] + values["mood"] + values["energy"] + (6 - values["pain"])) / 5, 1)
    if wellness >= 4:
        summary_text = "오늘의 회복 리듬이 좋아요"
    elif wellness >= 3:
        summary_text = "괜찮아요, 작은 휴식을 더해요"
    else:
        summary_text = "오늘은 도움을 요청해도 괜찮아요"
    item = CheckIn.objects.create(**values, note=str(body.get("note", ""))[:240], summary=summary_text)
    return JsonResponse({"ok": True, "summary": summary_text, "wellness": wellness, "id": item.id})


def summary(request):
    rows = list(CheckIn.objects.values("sleep", "meal", "mood", "pain", "energy")[:14])
    if rows:
        frame = pd.DataFrame(rows)
        averages = frame.mean(numeric_only=True).round(1).to_dict()
        latest = rows[0]
    else:
        averages = {"sleep": 3.4, "meal": 3.8, "mood": 3.2, "pain": 2.1, "energy": 3.0}
        latest = {"sleep": 3, "meal": 4, "mood": 3, "pain": 2, "energy": 3}
    return JsonResponse({"averages": averages, "latest": latest, "count": len(rows)})


@csrf_exempt
@require_http_methods(["POST"])
def dashboard_record(request):
    body = _json_body(request)
    record_type = str(body.get("type", "")).strip()
    if record_type == "family":
        item = FamilyMember.objects.create(name=str(body.get("name", "우리 가족"))[:40], relation=str(body.get("relation", "가족"))[:30])
        return JsonResponse({"ok": True, "message": "가족 구성원을 추가했어요.", "id": item.id})
    if record_type == "growth":
        item = GrowthLog.objects.create(weight=float(body.get("weight")) if body.get("weight") else None, height=float(body.get("height")) if body.get("height") else None, sleep_hours=float(body.get("sleep_hours")) if body.get("sleep_hours") else None, note=str(body.get("note", ""))[:240])
        return JsonResponse({"ok": True, "message": "성장·생활 기록을 저장했어요.", "id": item.id})
    if record_type == "food":
        item = FoodLog.objects.create(food_name=str(body.get("food_name", "새 음식"))[:80], meal_type=str(body.get("meal_type", "이유식"))[:30], allergy_checked=bool(body.get("allergy_checked")), reaction=str(body.get("reaction", ""))[:240])
        return JsonResponse({"ok": True, "message": "이유식·알레르기 기록을 저장했어요.", "id": item.id})
    if record_type == "schedule":
        item = ScheduleItem.objects.create(title=str(body.get("title", "새 일정"))[:100], schedule_date=body.get("schedule_date") or date.today(), done=False)
        return JsonResponse({"ok": True, "message": "일정과 체크리스트에 추가했어요.", "id": item.id})
    if record_type == "photo":
        item = PhotoMemory.objects.create(title=str(body.get("title", "오늘의 사진"))[:100], image_url=str(body.get("image_url", ""))[:500], note=str(body.get("note", ""))[:240])
        return JsonResponse({"ok": True, "message": "사진 기록을 저장했어요.", "id": item.id})
    return JsonResponse({"ok": False, "message": "기록 종류를 확인해주세요."}, status=400)


def dashboard_data(request):
    growth_rows = list(GrowthLog.objects.values("weight", "height", "sleep_hours"))
    food_rows = list(FoodLog.objects.values("food_name", "allergy_checked", "reaction"))
    if growth_rows:
        frame = pd.DataFrame(growth_rows)
        averages = frame.mean(numeric_only=True).round(1).fillna(0).to_dict()
    else:
        averages = {"weight": 0, "height": 0, "sleep_hours": 0}
    allergy_count = sum(1 for row in food_rows if row["allergy_checked"])
    return JsonResponse({"growth_averages": averages, "food_count": len(food_rows), "allergy_checked_count": allergy_count})


@csrf_exempt
@require_http_methods(["POST"])
def dashboard_analysis(request):
    growth_rows = list(GrowthLog.objects.values("weight", "height", "sleep_hours", "note")[:14])
    food_rows = list(FoodLog.objects.values("food_name", "allergy_checked", "reaction")[:14])
    schedule_count = ScheduleItem.objects.filter(done=False).count()
    if growth_rows:
        frame = pd.DataFrame(growth_rows)
        averages = frame.mean(numeric_only=True).round(1).fillna(0).to_dict()
    else:
        averages = {"weight": 0, "height": 0, "sleep_hours": 0}
    question = f"성장 기록 평균 {averages}, 이유식 기록 {len(food_rows)}개, 확인할 일정 {schedule_count}개를 바탕으로 보호자에게 다음에 살펴볼 점을 한국어로 3문장 이내로 안내해줘. 진단하지 말고 참고용이라고 알려줘."
    answer = None
    used_openai = False
    api_key = os.environ.get("OPENAI_API_KEY")
    if api_key:
        try:
            from openai import OpenAI
            client = OpenAI(api_key=api_key, base_url=os.environ.get("OPENAI_API_BASE") or None)
            response = client.chat.completions.create(
                model=os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
                messages=[
                    {"role": "system", "content": "당신은 임신·육아 기록을 정리해주는 친절한 안내자입니다. 의료 진단이나 확정 판단을 하지 말고, 보호자가 다음에 기록하거나 상담할 내용을 짧게 알려주세요."},
                    {"role": "user", "content": question},
                ],
                temperature=0.2,
                max_tokens=300,
            )
            answer = response.choices[0].message.content
            used_openai = True
        except Exception:
            answer = None
    if not answer:
        if not growth_rows and not food_rows:
            answer = "아직 기록이 많지 않아요. 오늘의 체중·키·수면 시간이나 먹은 음식을 하나만 먼저 기록해보세요. 기록이 쌓이면 최근 흐름을 더 쉽게 살펴볼 수 있어요."
        elif averages.get("sleep_hours", 0) and averages["sleep_hours"] < 10:
            answer = "최근 기록에서 수면 시간을 먼저 살펴볼 수 있어요. 수면과 식사 기록을 며칠 더 이어가고, 걱정되는 변화가 있으면 소아과 또는 담당 의료진과 상담해보세요."
        else:
            answer = "기록이 잘 쌓이고 있어요. 성장 수치와 이유식 반응을 날짜와 함께 계속 남기면 다음 상담 때 설명하기 쉬워요. 이 안내는 참고용이며 진단을 대신하지 않아요."
    return JsonResponse({"ok": True, "answer": answer, "used_openai": used_openai, "summary": {"growth": averages, "food_count": len(food_rows), "todo_count": schedule_count}})


@csrf_exempt
@require_http_methods(["POST"])
def epds(request):
    body = _json_body(request)
    answers = body.get("answers", [])
    try:
        score = sum(max(0, min(3, int(value))) for value in answers[:10])
    except (TypeError, ValueError):
        score = 0
    crisis_flag = len(answers) >= 10 and int(answers[9]) > 0
    if crisis_flag:
        label = "즉시 도움 연결"
        message = "자해 생각이 조금이라도 있었다면 혼자 있지 말고 지금 주변 사람에게 알린 뒤 119 또는 자살예방상담전화 109로 도움을 요청하세요."
    elif score >= 13:
        label = "상담 권장"
        message = "최근 마음이 많이 지쳐 있을 수 있어요. 정신건강의학과 또는 지역 정신건강복지센터 상담을 권합니다."
    elif score >= 9:
        label = "관찰과 대화 권장"
        message = "혼자 견디기보다 가족·친구와 상태를 나누고, 며칠 뒤 다시 확인하거나 상담기관에 문의해보세요."
    else:
        label = "낮은 위험 범위"
        message = "현재 답변만으로 큰 위험 신호는 보이지 않지만, 힘든 감정이 계속되면 언제든 도움을 요청하세요."
    result = EpdsResult.objects.create(score=score, crisis_flag=crisis_flag, result_label=label)
    return JsonResponse({"ok": True, "score": score, "label": label, "message": message, "id": result.id})


def _serialize_post(post):
    return {
        "id": post.id,
        "nickname": post.nickname,
        "category": post.category,
        "title": post.title,
        "content": post.content,
        "likes": post.likes,
        "comments": post.comments.count(),
        "created_at": post.created_at.strftime("%m/%d %H:%M"),
    }


@csrf_exempt
@require_http_methods(["GET", "POST"])
def posts(request):
    if request.method == "GET":
        return JsonResponse({"items": [_serialize_post(post) for post in CommunityPost.objects.all()[:20]], "demo": DEMO_POSTS})
    body = _json_body(request)
    title = str(body.get("title", "")).strip()[:100]
    content = str(body.get("content", "")).strip()[:1000]
    if not title or not content:
        return JsonResponse({"ok": False, "message": "제목과 내용을 모두 입력해주세요."}, status=400)
    post = CommunityPost.objects.create(
        nickname=str(body.get("nickname", "익명 엄마")).strip()[:30] or "익명 엄마",
        category=str(body.get("category", "일상"))[:30],
        title=title,
        content=content,
    )
    return JsonResponse({"ok": True, "item": _serialize_post(post)})


@csrf_exempt
@require_http_methods(["POST"])
def like_post(request, post_id):
    if isinstance(post_id, int):
        post = CommunityPost.objects.filter(id=post_id).first()
        if post:
            post.likes += 1
            post.save(update_fields=["likes"])
            return JsonResponse({"ok": True, "likes": post.likes})
    return JsonResponse({"ok": False, "likes": 1})


@csrf_exempt
@require_http_methods(["POST"])
def comments(request, post_id):
    post = CommunityPost.objects.filter(id=post_id).first()
    body = _json_body(request)
    content = str(body.get("content", "")).strip()[:240]
    if not post or not content:
        return JsonResponse({"ok": False, "message": "댓글을 입력해주세요."}, status=400)
    comment = Comment.objects.create(post=post, nickname=str(body.get("nickname", "익명 엄마"))[:30], content=content)
    return JsonResponse({"ok": True, "comment": {"nickname": comment.nickname, "content": comment.content}})


def _fallback_answer(question):
    lower = question.lower()
    if any(word in lower for word in ["열", "호흡", "피", "경련", "의식"]):
        return "말씀하신 증상은 온라인 답변만으로 안전하게 판단하기 어렵습니다. 증상이 심하거나 갑자기 악화되면 119 또는 가까운 응급실에 연락하세요. 그렇지 않더라도 오늘 진료가 필요한지 의료기관에 전화해 확인해 주세요."
    if any(word in lower for word in ["수유", "모유", "분유"]):
        return "수유량과 간격은 아기의 월령과 성장 상태에 따라 달라질 수 있어요. 아기의 소변량, 활력, 체중 변화와 함께 보시고, 걱정되는 변화가 있으면 소아과에 상담해 주세요. 엄마도 물과 식사를 챙기고 통증이 심하면 산부인과에 알려주세요."
    if any(word in lower for word in ["잠", "수면", "피곤"]):
        return "완벽한 수면표보다 엄마와 아기가 안전하게 쉬는 환경이 먼저예요. 가능하면 보호자와 교대 휴식을 정하고, 잠이 부족해 일상 유지가 어렵다면 가족·지역 상담기관에 도움을 요청해 보세요."
    return "질문을 남겨주셔서 고마워요. 증상과 상황은 사람마다 달라 온라인 답변은 참고용으로만 봐주세요. 지금 할 수 있는 작은 행동은 물 한 잔과 휴식 시간을 확보하고, 걱정되는 증상은 날짜·강도와 함께 기록해 의료진에게 보여주는 것입니다."


@csrf_exempt
@require_http_methods(["POST"])
def ai_consult(request):
    body = _json_body(request)
    question = str(body.get("question", "")).strip()[:1000]
    if not question:
        return JsonResponse({"ok": False, "message": "질문을 입력해주세요."}, status=400)
    answer = None
    used_openai = False
    api_key = os.environ.get("OPENAI_API_KEY")
    if api_key:
        try:
            from openai import OpenAI
            client = OpenAI(api_key=api_key, base_url=os.environ.get("OPENAI_API_BASE") or None)
            response = client.chat.completions.create(
                model=os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
                messages=[
                    {"role": "system", "content": "당신은 산모와 보호자를 돕는 친절한 정보 안내자입니다. 진단·처방을 하지 말고, 응급 증상은 119나 의료기관 연결을 우선 안내하세요. 답변은 한국어 3문단 이내로 짧고 구체적으로 작성하세요."},
                    {"role": "user", "content": question},
                ],
                temperature=0.2,
                max_tokens=500,
            )
            answer = response.choices[0].message.content
            used_openai = True
        except Exception:
            answer = None
    return JsonResponse({"ok": True, "answer": answer or _fallback_answer(question), "used_openai": used_openai, "disclaimer": "AI 답변은 참고용이며 의료진의 진단을 대신하지 않습니다."})
