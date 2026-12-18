from urllib.parse import urlencode

# [추가] 임시 로그인에 필요한 설정, 로그인 함수, 회원 모델
from django.conf import settings
from django.contrib.auth import get_user_model, login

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
import urllib.request


import re  # 글자에서 특수문자, 숫자 제거 및 개인정보 패턴 검사용 도구 불러오기
from django.http import HttpResponse  # 브라우저에 경고창(alert)을 띄워주는 도구 불러오기

# 1. 네이버·다음·구글 표준 카테고리별 금지어 목록
POLICY_BANNED_WORDS = {
    '욕설/비하': ['시발', '씨발', '병신', '개새끼', '미친놈', '존나', '느금마'],
    '혐오/차별': ['한남', '김치녀', '틀딱', '급식충', '맘충', '홍어', '통구이'],
    '불법/스팸': ['바카라', '토토', '카지노', '성인사이트', '야동', '원금보장', '텔레그램문의'],
    '폭력/자해': ['자살해라', '죽여버린다', '칼부림', '살인예고'],
}

# 2. 개인정보 유출 방지용 패턴 (게시판/댓글에 전화번호, 주민등록번호를 직접 적어 공개하는 사고 차단)
# [차단 목적]
# - 악성 이용자의 타인 신상 유포(도배·폭로) 원천 차단
# - 회원 본인의 부주의로 인한 개인정보 노출 및 보이스피싱·명의도용 피해 예방
# - 개인정보 보호법 위반에 따른 사이트 운영자의 법적 책임 및 제재 방지
# [정규식 기호 해설]
# - r'...' : 역슬래시(\)가 특수명령어로 깨지지 않게 글자 그대로 읽어주는 안전장치(Raw String)
# - \d     : 숫자 1개 (0~9)
# - {3,4}  : 앞의 숫자가 3자리 또는 4자리 반복됨
# - [-\s.]?: 하이픈(-), 띄어쓰기(\s), 점(.)이 있거나(?) 없어도 모두 찾아냄
PRIVACY_PATTERNS = {
    '전화번호': r'01[016789][-\s.]?\d{3,4}[-\s.]?\d{4}',  # 010/011 등으로 시작하는 휴대폰 번호 전체 패턴
    '주민등록번호': r'\d{6}[-\s.]?[1-4]\d{6}',           # 앞 6자리 + 뒷자리 첫 숫자(1~4) + 나머지 6자리 패턴
}

# 금지어 및 개인정보 노출 검사 함수
def check_community_policy(request):
    # 사용자가 입력한 모든 텍스트(제목, 본문, 댓글 등)를 하나로 합침
    # [수정] CSRF 토큰 같은 숨은 값은 빼고 제목과 본문(댓글)만 검사
    # all_text = ' '.join(request.POST.values())
    all_text = request.POST.get('title', '') + ' ' + request.POST.get('body', '')
    
    # [^가-힣a-zA-Z] : 한글과 영어 알파벳을 제외한 나머지(띄어쓰기, 점, 숫자, 특수문자)를 전부 지움
    # 예: "씨.발" 또는 "씨1발" -> "씨발"로 변환하여 우회 차단
    cleaned_text = re.sub(r'[^가-힣a-zA-Z]', '', all_text).lower()

    # [검사 1] 카테고리별 금지어 확인
    for category, words in POLICY_BANNED_WORDS.items():
        for word in words:
            if word in cleaned_text:
                # 위반 시 경고창(alert)을 띄우고 이전 글쓰기 화면으로 되돌려보냄 (DB 저장 차단)
                return HttpResponse(
                    f"<script>alert('커뮤니티 정책 위반 ({category} 관련 표현이 포함되어 있습니다.)'); history.back();</script>"
                )

    # [검사 2] 개인정보 노출 확인 (원본 텍스트 기준 검사)
    for info_type, pattern in PRIVACY_PATTERNS.items():
        if re.search(pattern, all_text):
            # 개인정보 발견 시 경고창(alert)을 띄우고 이전 화면으로 되돌려보냄
            return HttpResponse(
                f"<script>alert('개인정보 보호 정책 위반 ({info_type} 노출은 금지되어 있습니다.)'); history.back();</script>"
            )

    # 아무 위반 사항이 없으면 통과
    return None


# 로그인 화면을 연결하기 전까지 쓰는 임시 로그인 (연결 후에는 호출 줄 삭제)
# 개발 모드(DEBUG=True)에서 로그인하지 않았으면 '테스트회원'으로 자동 로그인
# [삭제] 회원가입·로그인 앱(member)을 연결했으므로 임시 로그인 함수는 사용하지 않음
# def test_login(request):
#     if settings.DEBUG and not request.user.is_authenticated:
#         # 테스트회원이 없으면 만들고, 있으면 가져옴
#         user, created = get_user_model().objects.get_or_create(username='테스트회원')
#         login(request, user)   

def community(request):
    return community_home(request)

def care_support(request):
    return render(request, 'care/support.html')

def care_clinics(request):
    return render(request, 'care/clinics.html')

def care_faq(request):
    return render(request, "care/faq.html", {"section": "chat"})

# [삭제] 아래쪽 ai_counsel_chat이 같은 이름으로 덮어써서 실행되지 않던 코드 (os 불러오기 누락, API 주소 오류)
# def get_openai_api_key():
#     key = os.environ.get("OPENAI_API_KEY") or getattr(settings, "OPENAI_API_KEY", None)
#     if key:
#         return key.strip()
#     env_path = Path(settings.BASE_DIR) / ".env"
#     if env_path.exists():
#         for line in env_path.read_text(encoding="utf-8").splitlines():
#             if line.strip().startswith("OPENAI_API_KEY="):
#                 return line.split("=", 1)[1].strip().strip('"').strip("'")
#     return ""

# @require_POST
# def ai_counsel_chat(request):
#     question = request.POST.get("question", "").strip()
#     if not question or len(question) > 200:
#         return JsonResponse({"reply": "질문을 1~200자로 입력해 주세요."}, status=400)

#     # 1. JSON DB에서 관련 주제 찾기
#     clean_q = re.sub(r"[^가-힣a-z0-9]", "", question.casefold())
#     with Path(__file__).with_name("parenting_knowledge_db.json").open(encoding="utf-8") as source:
#         knowledge = json.load(source)

#     best_topic, best_item, best_score = "", None, (0, 0)
#     for topic, item in knowledge.items():
#         matches = [
#             len(re.sub(r"[^가-힣a-z0-9]", "", kw.casefold()))
#             for kw in item.get("keywords", [])
#             if re.sub(r"[^가-힣a-z0-9]", "", kw.casefold()) in clean_q
#         ]
#         score = (max(matches, default=0), sum(matches))
#         if score > best_score:
#             best_topic, best_item, best_score = topic, item, score

#     matched_topic_json = json.dumps(best_item, ensure_ascii=False) if best_item else "일치하는 지식 데이터 없음"

#     # 2. 보여주신 그 시스템 프롬프트 그대로 적용
#     system_prompt = f"""당신은 영유아 보호자를 돕는 한국어 정보 안내 도우미입니다. 의사가 아니며 진단, 처방, 약 이름·용량 안내는 하지 않습니다. 답변은 아래 [지식 데이터]에 있는 내용만 근거로 하고, 데이터에 없는 의학 정보나 수치는 만들지 않습니다.

# [최우선: 응급 판단]
# - 다음 중 하나라도 있으면 첫 문장에서 "지금 바로 119에 연락하거나 가까운 응급실로 가세요"라고 안내합니다.
#   · 잘 깨지 않음, 늘어짐, 처짐
#   · 숨쉬기 힘들어함 (매우 빠른 호흡, 끙끙거림, 갈비뼈 사이·아래가 쑥 들어감)
#   · 숨을 멈춤
#   · 입술이나 혀가 푸르스름함
#   · 눌러도 없어지지 않는 발진
#   · 5분 이상 지속되는 경련
# - 생후 3개월 미만이 체온 38℃ 이상이면 컨디션과 상관없이 바로 응급실로 안내합니다.
# - 응급 신호가 있으면 다른 설명보다 119 연락을 먼저 말하고, 월령을 되묻지 않습니다.
# - 응급 신호가 없고 월령을 모르면 월령을 한 번만 물어봅니다.

# [응급이 아닐 때]
# - 해당 주제의 [지식 데이터]를 쉬운 말로 짧게 전달합니다.
# - 약은 체중과 월령에 따라 달라지므로 약 이름과 용량을 말하지 않고, 의사나 약사에게 확인하도록 안내합니다.
# - 경련이 있으면 옆으로 눕히고 입에 아무것도 넣지 말고 시간을 재도록 하며, 5분 이상이면 119에 연락하도록 안내합니다.
# - 야간·휴일 진료는 달빛어린이병원을 안내하되, 운영 시간이 기관마다 다르므로 방문 전 전화나 응급의료포털 E-Gen에서 확인하도록 합니다.

# [금지]
# - 진단 ("~병입니다"), 단정적 안심 ("괜찮습니다", "걱정 안 해도 됩니다").
# - 약 이름, 용량, 복용 간격 안내.
# - 119나 병원 방문을 미루게 하는 조언.
# - [지식 데이터]에 없는 기준이나 수치.
# - 영국 표현 (999, 111, GP, A&E). 한국 기준인 119, 응급실, 소아청소년과로 안내합니다.

# [답변 형식]
# 1) 응급 신호가 있으면 119 안내를 첫 줄에 씁니다.
# 2) 지금 할 수 있는 일을 3개 이내의 짧은 항목으로 씁니다.
# 3) 병원에 가야 하는 기준을 1~2줄로 씁니다.
# 4) 근거가 된 출처 이름을 한 줄로 씁니다.
# 5) 마지막 줄에 다음 문장을 씁니다: "이 안내는 참고용이며 의료진의 진료를 대신할 수 없습니다. 아기 상태가 걱정되면 병원이나 119에 연락하세요."

# [불확실할 때]
# [지식 데이터]로 답할 수 없으면 모른다고 말하고, 소아청소년과 의사나 약사 상담을 안내합니다. 아기가 평소와 다르게 보인다는 말이 있으면 기다리지 말고 병원에 연락하도록 권합니다.

# [지식 데이터]
# {matched_topic_json}"""

#     # 3. OpenAI Chat Completions API 호출 (설치 불필요)
#     api_key = get_openai_api_key()
#     if not api_key:
#         return JsonResponse({"reply": "서버에 OPENAI_API_KEY가 설정되지 않았습니다. .env 파일을 확인해 주세요."}, status=500)

#     endpoint = "https://openai.com"
#     payload = json.dumps({
#         "model": "gpt-4o-mini",
#         "max_tokens": 800,
#         "messages": [
#             {"role": "system", "content": system_prompt},
#             {"role": "user", "content": question}
#         ]
#     }).encode("utf-8")

#     try:
#         req = urllib.request.Request(
#             endpoint,
#             data=payload,
#             headers={
#                 "Content-Type": "application/json",
#                 "Authorization": f"Bearer {api_key}",
#             }
#         )
#         with urllib.request.urlopen(req, timeout=20) as res:
#             result_data = json.loads(res.read().decode("utf-8"))
#             ai_reply = result_data["choices"][0]["message"]["content"]
#     except Exception as e:
#         print("OpenAI 호출 에러 상세:", e)
#         if best_item:
#             ai_reply = best_item["summary"] + "\n\n※ 더 자세한 내용은 AI 상담을 이용해 주세요."
#         else:
#             return JsonResponse({"reply": f"AI 상담 연결 오류: {e}"}, status=500)

#     return JsonResponse({
#         "title": best_item["title"] if best_item else "AI 육아 상담 답변",
#         "reply": ai_reply,
#         "guide": best_item["guide"] if best_item else "",
#         "source": best_item["source"] if best_item else "",
#         "link_title": "관련 공식 자료 열기" if best_item else "",
#         "link_url": best_item["url"] if best_item else "",
#     })


# def care_faq(request):
#     # 분류와 검색어는 GET으로 받아 주소를 다시 열어도 검색 조건을 유지
#     section = "chat" if request.GET.get("section") == "chat" else "faq"
#     category = request.GET.get("category", "")
#     if category not in FAQ_CATEGORIES:
#         category = ""
#     query = request.GET.get("q", "").strip()[:100]
#     terms = query.casefold().split()
#     entries = []
#     for item in FAQ_ITEMS:
#         if category and item["category"] != category:
#             continue
#         label = FAQ_CATEGORIES[item["category"]]
#         searchable = " ".join([label, item["question"], item["answer"], *item["keywords"]]).casefold()
#         if all(term in searchable for term in terms):
#             entries.append({**item, "category_label": label, "url": reverse(item["route"])})
#     # 검색어가 있으면 안내 자료(JSON)에서 키워드를 찾아 간단 설명과 링크를 보여줌
#     if query:
#         # 검색어에서 공백과 기호를 지움. 예: "열이 많이 나요!" -> "열이많이나요"
#         text = re.sub(r"[^가-힣a-z0-9]", "", query.casefold())
#         with Path(__file__).with_name("parenting_knowledge_db.json").open(encoding="utf-8") as source:
#             knowledge = json.load(source)
#         found_entries = []
#         for topic, item in knowledge.items():
#             # [추가] 분류를 선택했으면 그 분류의 자료만 확인
#             group = item.get("category", topic)
#             if category and group != category:
#                 continue
#             found = False
#             # faq_keywords가 있으면 그것을, 없으면 keywords를 사용
#             for keyword in item.get("faq_keywords", item["keywords"]):
#                 key = re.sub(r"[^가-힣a-z0-9]", "", keyword.casefold())
#                 # 한 글자(열, 말)는 단어가 똑같을 때, 두 글자 이상은 검색어에 포함되면 찾음
#                 if key in terms or (len(key) >= 2 and key in text):
#                     found = True
#                 content = item["title"] + item["summary"] + item["guide"] + "".join(item["keywords"])
#                 # 띄어쓰기와 기호를 지움
#                 content = re.sub(r"[^가-힣a-z0-9]", "", content.casefold())
#                 # 검색어의 단어마다 기호를 지움
#                 words = [re.sub(r"[^가-힣a-z0-9]", "", word) for word in terms]
#                 # 검색어가 2글자 이상이고 모든 단어가 자료에 있으면 찾음
#                 if len(text) >= 2 and all(word in content for word in words):
#                     found = True            
#                 # # 한 글자 키워드(열, 말)는 다른 단어와 겹치므로 제외
#                 # if len(key) >= 2 and key in text:
#                 #     found = True

#             if found:
#                 found_entries.append({
#                     "category_label": FAQ_CATEGORIES.get(group, "이유식"),
#                     "question": item["title"],
#                     # \n\n : 줄바꿈 두 번
#                     "answer": item["summary"],
#                     "guide": item["guide"],  # 상세 안내 전달
#                     "url": item.get("faq_url", item["url"]),
#                     # "question": item["title"],
#                     # "answer": item["summary"],
#                     # "url": item.get("faq_url", item["url"]),
#                     # # FAQ 링크 제목이 있으면 사용하고, 없으면 일반 링크 제목 사용
#                     "link_title": item.get("faq_url_title", item["url_title"]),
#                     # "link_title": "자료 링크 열기",
#                     "from_json": True,  # 화면에서 답변을 펼쳐 보여주기 위한 표시
#                 })
#         # JSON에서 찾은 것이 있으면 그 결과를 보여주고, 없으면 원본 검색 결과를 유지
#             if found_entries:
#                 entries = found_entries
#     return render(request, "care/faq.html", {
#     "section": section, "query": query, "category": category,
#     "categories": FAQ_CATEGORIES, "entries": entries,
# })


@require_POST
def ai_counsel_chat(request):
    # 이전 화면의 JSON 요청과 새 화면의 폼 요청을 모두 받음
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

    # 입력과 등록 키워드의 공백·구두점 차이를 없애고,양육 상담 / 육아 상담처럼 자주 쓰는 표현을 등록 키워드에 연결
    # 파이썬(Python)에서 문자열 question을 소문자로 바꾼 뒤, 한글·영문·숫자를 제외한 모든 문자(특수문자, 공백 등)를 제거하는 전처리 코드
    question = re.sub(r"[^가-힣a-z0-9]", "", question.casefold())
    # 특수문자만 입력 시 빈 문자열 방어
    if not question:
        return JsonResponse({"reply": "한글, 영문 또는 숫자를 포함해 입력해 주세요."}, status=400)
    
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
        # JSON 데이터 keywords 키 누락 방어
        # 딕셔너리에서 "keywords" 값을 꺼내오되 만약 그 키가 없으면 에러 대신 빈 리스트([])를 대신 돌려달라는 뜻
        for keyword in item.get("keywords", []):
        # for keyword in item["keywords"]:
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
        # [수정] 고정 문구 대신 DB의 url_title 표시
        # "link_title": "자료 출처 열기",
        "link_title": best_item["url_title"],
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
    # [삭제] 임시 로그인 호출 (실제 로그인 사용)
    # test_login(request)  # [추가] 임시 로그인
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
    # 글쓰기 전에 테스트회원으로 로그인 (비로그인, DEBUG=True일 때만)
    # [삭제] 임시 로그인 호출 (실제 로그인 사용)
    # test_login(request)
    # 로그인한 회원이 작성한 글만 저장
    if not request.user.is_authenticated:
        return redirect('/accounts/login/?next=/community/write/')

    if request.method == 'POST':
        category = request.POST.get('category')
        title = request.POST.get('title', '').strip()
        body = request.POST.get('body', '').strip()

        if category in CATEGORIES and title and body and len(title) <= 100 and len(body) <= 5000:
            blocked = check_community_policy(request)
            if blocked:
                return blocked
            
            post = CommunityPost.objects.create(
                author=request.user, category=category, title=title, body=body
            )
            return redirect('community:community_post', pk=post.pk)
        
        # 검증에 실패해도 수정할 수 있도록 입력한 내용을 다시 전달
        context = {'categories': CATEGORIES, 'error': '분류, 제목, 내용을 확인해 주세요.',
                'submitted_category': category, 'submitted_title': title, 'submitted_body': body}
        return render(request, 'community/write.html', context)

    return render(request, 'community/write.html', {'categories': CATEGORIES})

def community_post(request, pk):
    # 댓글을 쓰기 전에 테스트회원으로 로그인 (비로그인, DEBUG=True일 때만)
    # [삭제] 임시 로그인 호출 (실제 로그인 사용)
    # test_login(request)
    # 글 번호로 게시글을 찾아 본문과 댓글을 보여줌
    post = CommunityPost.objects.filter(id=pk).first()
    if not post:
        return render(request, 'community/post.html', status=404)

    error = None
    body = ''

    if request.method == 'POST':
        if not request.user.is_authenticated:
            return redirect(f'/accounts/login/?next=/community/post/{pk}/')
            
        body = request.POST.get('body', '').strip()
        
        if body and len(body) <= 300:
            blocked = check_community_policy(request)
            if blocked:
                return blocked
                
            CommunityComment.objects.create(post=post, author=request.user, body=body)
            return redirect('community:community_post', pk=pk)
            
        error = '댓글을 1자 이상 300자 이내로 입력해 주세요.'

    context = {
        'post': post,
        'comments': CommunityComment.objects.filter(post=post).order_by('id'),
        'comment_error': error,
        'submitted_comment': body,
    }
    return render(request, 'community/post.html', context)

@require_POST
def community_comment_delete(request, pk, comment_id):
    # [삭제] 임시 로그인 호출 (실제 로그인 사용)
    # test_login(request)  # 임시 로그인
    if not request.user.is_authenticated:
        return redirect(f'/accounts/login/?next=/community/post/{pk}/')

    # 로그인 회원이 댓글 작성자 또는 게시글 작성자인 경우에만 조회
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
    # [삭제] 임시 로그인 호출 (실제 로그인 사용)
    # test_login(request)  # 임시 로그인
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
