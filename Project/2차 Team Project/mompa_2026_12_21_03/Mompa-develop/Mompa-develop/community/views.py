from urllib.parse import urlencode

from django.db.models import Q
from django.db.models.deletion import ProtectedError
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST
from .models import BabyObservation, CommunityComment, CommunityPost

from member.models import Member
from child.models import Child, GrowthMeasurement
from django.utils import timezone

import os
import json
from pathlib import Path
import time
from dotenv import load_dotenv
from openai import OpenAI

from django.http import JsonResponse
import urllib.request
from django.core.paginator import Paginator
from .ai_counselor import get_ai_counsel_reply

import re  # 글자에서 특수문자, 숫자 제거 및 개인정보 패턴 검사용 도구 불러오기
from django.http import HttpResponse  # 브라우저에 경고창(alert)을 띄워주는 도구 불러오기


# 프로젝트 최상위 폴더 위치 지정
BASE_DIR = Path(__file__).resolve().parent.parent

# .env 파일 경로 지정 및 환경변수 로드
env_path = BASE_DIR / '.env'
load_dotenv(dotenv_path=env_path, override=True)

# .env 파일에 저장된 API 키 불러오기
api_key = (os.getenv('OPEN_AI_KEY') or '').strip()

# .env 파일 경로 확인
print('환경설정 파일 위치:', env_path)

# .env 파일 존재 여부 확인
print('환경설정 파일 존재 여부:', env_path.exists())

# API 키 불러오기 여부 확인
print('API 키 설정 여부:', bool(api_key))

# API 키가 있는 경우에만 클라이언트 연결
if api_key:
    print('API 키 불러오기 성공')
    client = OpenAI(api_key=api_key)
else:
    print('API 키 불러오기 실패')  
    client = None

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
    # CSRF 토큰 같은 숨은 값은 빼고 제목과 본문(댓글)만 검사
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


# 메인 프로젝트의 로그인 세션을 이용한 실제 회원 조회 함수
def get_member(request):
    # 회원 로그인 시 세션에 저장된 회원 고유 번호 조회
    session_id = request.session.get('session_id')
    # 회원 고유 번호가 없는 경우 비로그인 상태로 판단
    if not session_id:
        return None
    # 세션의 회원 고유 번호와 일치하는 활성 회원 조회
    member = Member.objects.filter(
        member_id=session_id,
        is_active=True
    ).first()
    # 삭제되거나 비활성화된 회원의 로그인 세션 초기화
    if not member:
        request.session.flush()
    # 조회된 실제 회원 객체 반환
    return member

# 커뮤니티 공통 오른쪽 배너 연결 함수
def community_render(request, template_name, context=None, status=200):

    # 기존 화면 전달 데이터가 없는 경우 빈 딕셔너리 생성
    if context is None:
        context = {}

    # 로그인 회원 정보 조회
    member = get_member(request)

    # 아이 정보 및 성장 기록 초기값 설정
    child = None
    has_child = False
    age_days = None
    latest_height = latest_weight = latest_head = None

    # 로그인 회원이 등록한 아이 정보 조회
    if member:
        child = Child.objects.filter(
            member_id=member.pk
        ).order_by('created_at', 'child_id').first()

        # 등록된 아이의 존재 여부 확인
        has_child = child is not None

        if has_child:

            # 아이의 생후 일수 계산
            age_days = (timezone.localdate() - child.birth_date).days

            # 등록된 아이의 성장 기록을 최신순으로 조회
            records = GrowthMeasurement.objects.filter(
                child=child
            ).order_by('-measured_date', '-growth_id')

            # 최근 키 측정 기록 조회
            latest_height = records.filter(
                height_cm__isnull=False
            ).first()

            # 최근 몸무게 측정 기록 조회
            latest_weight = records.filter(
                weight_kg__isnull=False
            ).first()

            # 최근 머리둘레 측정 기록 조회
            latest_head = records.filter(
                head_cm__isnull=False
            ).first()

    # 로그인 회원 정보 전달
    context['member'] = member

    # 로그인 회원의 오른쪽 배너 출력 여부 지정
    context['show_sidebar'] = member is not None

    # 오른쪽 배너의 아이 정보 및 성장 기록 전달
    context['has_child'] = has_child
    context['child'] = child
    context['age_days'] = age_days
    context['latest_height'] = latest_height
    context['latest_weight'] = latest_weight
    context['latest_head'] = latest_head

    # 기존 화면과 오른쪽 배너를 함께 출력
    return render(request, template_name, context, status=status)

def community(request):
    # 커뮤니티 메인 화면(게시글 목록/검색/페이징)은 아래 community_home 뷰가 실제 처리
    return community_home(request)


def care_support(request):
    # 로그인 세션을 이용한 실제 회원 정보 조회
    member = get_member(request)
    # 비로그인 회원의 상담 기관 화면 접근 차단
    if not member:
        return redirect('member:login')
    # 상담 기관 안내 화면 출력
    return community_render(request, 'care/support.html') 


def care_clinics(request):
    # 로그인 세션을 이용한 실제 회원 정보 조회
    member = get_member(request)
    # 비로그인 회원의 소아 진료 화면 접근 차단
    if not member:
        return redirect('member:login')
    # 소아 진료 안내 화면 출력
    return community_render(request, 'care/clinics.html')


@require_POST
def ai_counsel_chat(request):

    # ==================================================
    # 1. 로그인 회원 확인
    # ==================================================

    # 기존 메인 프로젝트의 로그인 세션을 이용한 회원 조회
    member = get_member(request)

    # OpenAI API 연결 실패 시 등록된 JSON 자료를 이용한 임시 안내
    # 로그인 회원인지 확인하여 비로그인 회원의 상담 요청 차단
    if not member:

        # HTTP 401 : 로그인이 필요한 상태를 HTML에 전달
        return JsonResponse({
            "reply": "로그인 후 이용해 주세요."
        }, status=401)

    # ==================================================
    # 2. 상담 종료 버튼 처리
    # ==================================================

    # HTML에서 전송한 상담 종료 요청 확인
    if request.POST.get("action") == "end_counsel":

        # 기존 AI 상담 상태 초기화
        request.session["is_openai_mode"] = False
        request.session["waiting_yes"] = False
        request.session["saved_topic"] = None

        # 이전 상담 질문과 답변 초기화
        request.session["counsel_history"] = []

        # 로그인 세션은 유지하고 AI 상담만 종료
        # 상담 종료 시 OpenAI API 호출 없음
        return JsonResponse({
            "topic": "counsel_end",
            "reply": "AI 상담이 종료되었습니다."
        })

    # ==================================================
    # 3. 사용자 질문 및 추천 질문 확인
    # ==================================================

    # 질문 입력창에서 전송한 원본 질문 가져오기
    raw_question = request.POST.get("question", "").strip()

    # 추천 질문 버튼에서 전달한 JSON 주제 번호 가져오기
    # 직접 입력한 질문은 빈 문자열로 전달
    selected_topic = request.POST.get("selected_topic", "").strip()

    # 질문이 비어 있거나 200자를 초과한 경우 차단
    if not raw_question or len(raw_question) > 200:
        return JsonResponse({
            "reply": "질문을 1~200자로 입력해 주세요."
        }, status=400)

    # 기존 개인정보 검사 패턴을 이용한
    # 전화번호 및 주민등록번호의 외부 API 전송 방지
    for info_type, pattern in PRIVACY_PATTERNS.items():

        if re.search(pattern, raw_question):

            return JsonResponse({
                "reply": f"{info_type} 등 개인정보를 제외하고 입력해 주세요."
            }, status=400)

    # 띄어쓰기와 특수문자를 제거한 키워드 비교용 질문 생성
    cleaned_q = re.sub(
        r"[^가-힣a-z0-9]",
        "",
        raw_question.casefold()
    )

    if not cleaned_q:
        return JsonResponse({
            "reply": "상담할 내용을 입력해 주세요."
        }, status=400)

    # ==================================================
    # 4. 기존 육아 JSON 자료 불러오기
    # ==================================================

    # 현재 views.py와 동일한 community 폴더의 JSON 파일 읽기
    try:

        with Path(__file__).with_name(
            "parenting_knowledge_db.json"
        ).open(encoding="utf-8") as source:

            knowledge = json.load(source)

    except (OSError, ValueError):

        # JSON 파일을 읽지 못한 경우 상담 처리 중단
        return JsonResponse({
            "reply": "육아 안내 자료를 불러오지 못했습니다."
        }, status=503)

    # ==================================================
    # 5. 이전 상담 주제 및 대화 이력 확인
    # ==================================================

    # 이전에 사용자가 상담한 JSON 주제의 고유 이름 조회
    saved_topic = request.session.get("saved_topic")

    # 이전 사용자 질문 및 AI 답변 조회
    history = request.session.get("counsel_history", [])

    # ==================================================
    # 6. 기존 유사 검색어 유지
    # ==================================================

    # JSON 키워드와 표현이 다른 질문도 검색하기 위한 유사어 목록
    aliases = {
        "부모상담": ("육아상담", "부모교육"),
        "장난감대여": ("장난감빌리기", "장난감빌려주는곳"),
        "야간": ("밤진료", "야간진료", "늦은시간"),
        "휴일": ("공휴일", "일요일"),
        "열": ("발열", "열나요", "고열"),
        "영유아검진": ("아기검진", "영유아건강검진", "건강검진"),
        "선별검사": ("발달검사",),
        "이유식": ("이유식처음", "이유식언제"),
        "잠": ("잠을못자", "잠못자", "잠을안자"),
    }

    # 검색 결과의 초기값 설정
    best_topic = ""
    best_item = None
    best_score = (0, 0)

    # ==================================================
    # 7. 추천 질문을 클릭한 경우
    # ==================================================

    # 추천 질문의 주제가 실제 JSON 파일에 존재하는지 확인
    if selected_topic in knowledge:

        # 클릭한 추천 질문의 JSON 자료 선택
        best_topic = selected_topic
        best_item = knowledge[selected_topic]

    # ==================================================
    # 8. 직접 질문을 입력한 경우
    # ==================================================

    else:

        # 전체 JSON 자료를 Python 코드에서만 검색
        # OpenAI API에는 전체 JSON을 전달하지 않음
        for topic, item in knowledge.items():

            matches = []

            # 기존 keywords와 추가 faq_keywords를 함께 검색
            # faq_keywords 항목이 없는 경우 빈 리스트 사용
            keywords = (
                item.get("keywords", [])
                + item.get("faq_keywords", [])
            )

            # 중복된 검색어 제거
            for keyword in set(keywords):

                # 질문과 동일한 형식으로 키워드 변환
                key = re.sub(
                    r"[^가-힣a-z0-9]",
                    "",
                    keyword.casefold()
                )

                # 빈 키워드 제외
                if not key:
                    continue

                # 기존 키워드 및 유사 검색어 비교
                for term in (key, *aliases.get(key, ())):

                    # 한 글자 키워드의 잘못된 부분 일치 방지
                    # 예: 토요일의 '토'를 구토로 판단하는 문제 방지
                    if len(term) == 1:

                        if term == cleaned_q:
                            matches.append(1)

                    elif term in cleaned_q:

                        # 일치하는 검색어의 글자 수 기록
                        matches.append(len(term))

            # 가장 긴 검색어의 길이와 전체 일치 길이 계산
            score = (
                max(matches, default=0),
                sum(matches)
            )

            # 가장 관련성이 높은 주제 1개 선택
            if score > best_score:

                best_topic = topic
                best_item = item
                best_score = score

    # ==================================================
    # 9. 새로운 상담 주제 및 후속 질문 구분
    # ==================================================

    # 새롭게 일치하는 자료가 없고 이전 상담 주제가 있는 경우
    # 체온, 기간 등 짧은 후속 질문에 이전 상담 자료 활용
    if best_item is None:

        if isinstance(saved_topic, str) and saved_topic in knowledge:

            best_topic = saved_topic
            best_item = knowledge[saved_topic]

    # 이전 상담과 다른 JSON 주제가 검색된 경우
    # 관련 없는 기존 대화의 API 전송 방지
    if best_topic != saved_topic:

        history = []

    # ==================================================
    # 10. 로그인 회원이 등록한 아이의 월령 조회
    # ==================================================

    # 기존 오른쪽 아이 프로필과 동일한 아이 조회
    # 로그인 회원 본인이 등록한 아이만 조회
    child = Child.objects.filter(
        member_id=member.pk
    ).order_by('created_at', 'child_id').first()

    # 아이가 등록되지 않은 경우에도 age_info 초기화
    # age_info is not defined 오류 방지
    age_info = (
        "등록된 아이의 월령 정보가 없습니다. "
        "상담에 필요한 경우에만 월령을 질문하세요.\n\n"
    )

    if child and child.birth_date:

        # 현재 날짜 및 생후 일수 계산
        today = timezone.localdate()
        age_days = (today - child.birth_date).days

        # 출생 연도 및 월을 기준으로 생후 개월 수 계산
        age_months = (
            (today.year - child.birth_date.year) * 12
            + today.month - child.birth_date.month
        )

        # 이번 달의 출생일에 해당하는 날짜가 지나지 않은 경우
        # 완전히 지난 개월 수 계산을 위해 1개월 차감
        if today.day < child.birth_date.day:
            age_months -= 1

        # 미래 출생일 등 잘못된 월령 정보의 전달 방지
        if age_days >= 0:

            # 아이 이름과 생년월일을 제외한 상담용 월령 정보 생성
            age_info = (
                f"등록된 아이의 참고 월령: "
                f"생후 {age_months}개월, 생후 {age_days}일. "
                "다른 아이에 대한 질문이면 상담 대상을 확인하세요.\n\n"
            )

    # ==================================================
    # 11. 해당 주제의 자료만 추출
    # ==================================================

    matched_topic = None

    if best_item:

        # 검색된 자료 1개의 필요한 항목만 선택
        matched_topic = {
            "title": best_item.get("title", ""),
            "summary": best_item.get("summary", ""),
            "guide": best_item.get("guide", ""),
            "source": best_item.get("source", ""),
            "url_title": best_item.get("url_title", ""),
            "url": best_item.get("url", ""),
        }

    # ==================================================
    # 12. AI 상담 답변 생성
    # ==================================================

    # 현재 질문, 참고 월령, 최근 대화 및 검색된 자료 전달
    # '네'를 입력하지 않아도 바로 대화형 상담 시작
    ai_reply = get_ai_counsel_reply(
        age_info + raw_question,
        history=history,
        matched_topic=matched_topic
    )

    # OpenAI API 연결 실패 시 등록된 JSON 자료를 이용한 임시 안내
    if not ai_reply:

        # 검색된 JSON 자료가 존재하는 경우 기존 등록 자료 반환
        if matched_topic:

            return JsonResponse({
                "topic": best_topic,
                "title": matched_topic["title"],
                "reply": (
                    "현재 AI 상세 상담을 이용할 수 없어 "
                    "등록된 안내 자료를 보여드립니다.\n\n"
                    + matched_topic["summary"]
                    + "\n\n응급 상황에서는 119에 연락하세요."
                ),
                "source": matched_topic["source"],
                "link_title": matched_topic["url_title"],
                "link_url": matched_topic["url"],
            })

        # 등록된 자료도 없는 경우 기존 연결 오류 안내
        return JsonResponse({
            "reply": (
                "현재 AI 상담을 이용할 수 없습니다. "
                "응급 상황에서는 119에 연락하세요."
            )
        }, status=503)

    # ==================================================
    # 13. 현재 상담 질문과 답변 저장
    # ==================================================

    # 현재 사용자가 입력한 원본 질문 저장
    history.append({
        "role": "user",
        "content": raw_question
    })

    # OpenAI에서 생성한 답변 저장
    history.append({
        "role": "assistant",
        "content": ai_reply
    })

    # 다음 질문에 필요한 최근 대화 4개만 세션에 저장
    request.session["counsel_history"] = history[-4:]

    # 현재 상담 주제의 고유 이름 저장
    # 전체 JSON 자료를 세션에 저장하지 않음
    request.session["saved_topic"] = best_topic

    # ==================================================
    # 14. AI 답변 및 참고 출처를 HTML로 전달
    # ==================================================

    return JsonResponse({
        "topic": best_topic or "ai_counsel",
        "reply": ai_reply,

        # JSON 자료가 있는 경우 해당 자료의 출처 전달
        "title": matched_topic["title"] if matched_topic else "",
        "source": matched_topic["source"] if matched_topic else "",
        "link_title": matched_topic["url_title"] if matched_topic else "",
        "link_url": matched_topic["url"] if matched_topic else "",
    })


# ==================================================
# AI 상담 최초 화면 출력 함수
# ==================================================

def ai_counsel(request):

    # 기존 로그인 회원 확인 함수 사용
    member = get_member(request)

    # 비로그인 회원의 AI 상담 접근 차단
    if not member:
        return redirect('member:login')

    # AI 상담 페이지 최초 진입 시 이전 상담 상태 초기화
    request.session["is_openai_mode"] = False
    request.session["waiting_yes"] = False
    request.session["saved_topic"] = None
    request.session["counsel_history"] = []

    # ==================================================
    # 추천 질문에 사용할 JSON 자료 불러오기
    # ==================================================

    try:

        with Path(__file__).with_name(
            "parenting_knowledge_db.json"
        ).open(encoding="utf-8") as source:

            knowledge = json.load(source)

    except (OSError, ValueError):

        # JSON 파일을 읽지 못한 경우 빈 추천 질문 목록 사용
        knowledge = {}

    # ==================================================
    # 실제 JSON 주제에 대응하는 추천 질문 버튼 이름 지정
    # ==================================================

    labels = {
        "fever": "열",
        "cough": "기침",
        "fussy": "칭얼댐",
        "sleep": "수면",
        "weaning": "이유식",
        "diarrhea_vomit": "구토·설사",
        "development": "발달검진",
        "clinics": "야간진료",
        "support": "육아지원",
    }

    # HTML에 전달할 추천 질문 목록 초기화
    topics = []

    # labels에 지정한 순서대로 추천 질문 목록 생성
    for key, label in labels.items():

        # 실제 JSON 파일에 등록된 주제만 버튼 생성
        if key in knowledge:

            topics.append({
                "key": key,
                "label": label,
                "title": knowledge[key]["title"],
            })

    # 기존 community_render 함수를 사용하여
    # 추천 질문, 로그인 정보 및 오른쪽 아이 프로필 배너 전달
    # 최초 화면 출력 시 OpenAI API 호출 없음
    return community_render(
        request,
        "care/ai_counsel.html",
        {
            "topics": topics
        }
    )
    
def care_development(request):
    # 로그인 세션을 이용한 실제 회원 정보 조회
    member = get_member(request)

    # 비로그인 회원의 발달 체크 화면 접근 차단
    if not member:
        return redirect('member:login')

    # 사용자가 '확인' 버튼을 눌러 데이터를 전송(POST)했을 때 처리
    if request.method == 'POST':
        # HTML <select>에서 선택한 월령대(age)와 관찰 영역(area) 값을 공백 제거 후 추출
        age = request.POST.get('age', '').strip()
        area = request.POST.get('area', '').strip()

        # 허용된 월령대 및 관찰 영역인지 검증 (하이픈 '-'과 물결표 '~' 표기 모두 허용하여 입력 오류 방어)
        # 서비스에서 정상적으로 인정해 주는 월령 목록
        valid_ages = ['0-5개월', '6-11개월', '12-23개월', '24개월 이상', '0~5개월', '6~11개월', '12~23개월']

        # 만약 사용자가 보낸 age가 위 목록에 없으면(not in) 에러 화면으로 보냄
        if age not in valid_ages or area not in ['움직임', '소통', '놀이']:
            return community_render(request, 'care/development.html', {'error': True})

        # 외부 JSON 데이터베이스(infant_development_db.json)를 열어 월령별·영역별 발달 정보 로드
        with Path(__file__).with_name("infant_development_db.json").open(encoding="utf-8") as source:
            development_data = json.load(source)

        # HTML에서 물결표('0~5개월')로 넘어오더라도 JSON 키 형식인 하이픈('0-5개월')으로 통일해 정확히 매칭
        lookup_age = age.replace("~", "-")

        # 선택한 월령대와 관찰 영역에 해당하는 상세 발달 데이터(title, description, checklist, tip) 추출
        result = development_data.get(lookup_age, {}).get(area)

        # 선택 상태 유지를 위한 age, area와 조회된 발달 결과 result를 HTML 템플릿으로 전달
        return community_render(request, 'care/development.html',  {
            'age': age,
            'area': area,
            'result': result,
        })

    # 처음 페이지에 접속(GET)했을 때는 빈 발달 체크 선택 화면 렌더링
    return community_render(request, 'care/development.html')


def care_status(request):
    # 각 기능에서 로그인 여부와 작성자를 확인
    # 로그인 세션을 이용한 실제 회원 정보 조회
    member = get_member(request)

    # 비로그인 회원의 육아 일기 접근 차단 및 로그인 화면 이동
    if not member:
        return redirect('member:login')

    observation = ''
    error = ''

    if request.method == 'POST':
        # HTML 입력칸의 내용을 읽고 빈칸과 글자 수를 검사
        observation = request.POST.get('observation', '').strip()
        if not observation:
            error = '관찰 내용을 입력해 주세요.'
        # elif len(observation) > 300:
        #     error = '관찰 내용은 300자 이내로 입력해 주세요.'
        elif len(observation) > 200:
            error = '관찰 내용은 200자 이내로 입력해 주세요.'
        else:
            # 작성자는 서버에서 확인한 로그인 회원으로 지정
            # 설계도 기록은 아이가 필요하고 메모는 200자
            child = Child.objects.filter(member_id=member.pk).order_by('created_at', 'child_id').first()
            if child:
                BabyObservation.objects.create(child=child, body=observation)
                return redirect('community:care_status')
            # 등록된 아이가 없는 경우 오류 문구를 화면에 전달
            error = '아이를 먼저 등록해 주세요.'
            # 바로 이동하면 위의 오류 문구가 사라지므로 주석 처리
            # return redirect('community:care_status')

    # 로그인한 회원이 작성한 메모만 최신순으로 조회
    notes = BabyObservation.objects.filter(child__member=member).order_by('-created_at', '-id')
    return community_render(request, 'care/status.html',{
        'observation': observation,
        'error': error,
        'notes': notes,
    })


# 육아 일기 상세보기
def care_status_detail(request, note_id):
    # 각 기능에서 로그인 여부와 작성자를 확인
    member = get_member(request)   # 로그인한 팀 회원
    # 실제 회원 정보가 없는 경우 팀 로그인 화면으로 이동
    if not member:
        return redirect('member:login')

    # 클릭한 육아 일기 번호와 로그인한 작성자가
    # 모두 일치하는 육아 일기만 가져오기
    note = get_object_or_404(
        BabyObservation,
        pk=note_id,
        # author=request.user
        child__member=member
    )

    # 가져온 육아 일기(상세)와 목록을 함께 전달
    # 목록(notes)을 안 넘기면 상세 화면에서 목록이 사라지므로 함께 전달
    context = {
        'note': note,
        'notes': BabyObservation.objects.filter(child__member=member).order_by('-created_at', '-id'),
    }
    return community_render(request, 'care/status.html', context) 


@require_POST # 확인'이나 '전송' 버튼을 눌러서 데이터를 보낼 때만 문을 열어주겠다"는 뜻
def care_status_delete(request, note_id):
    # 각 기능에서 로그인 여부와 작성자를 확인
    member = get_member(request)   # 로그인한 팀 회원

    # 비로그인 회원의 육아 일기 삭제 요청 차단
    if not member:
        return redirect('member:login')

    # 메모 번호와 작성자가 모두 일치할 때만 한 건을 삭제
    # model.py에서 지정 (author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    note = get_object_or_404(BabyObservation, pk=note_id, child__member=member)
    note.delete()
    return redirect('community:care_status')


CATEGORIES = ['고민상담', '맘빠톡톡', '추천·후기', '동네소통']
SEARCH_FIELDS = {'title': '제목', 'body': '내용', 'all': '제목 + 내용'}

# [감성 효과] 현재 날짜(계절)와 시각(낮·노을·밤)을 판별해
# write.html에 넘겨줄 테마 이름을 만드는 함수
# community_write(글쓰기 뷰 함수)가 get_board_theme 함수를 호출하기 때문에, get_board_theme는 urls.py에 등록할 필요가 없다.
def get_board_theme():
    now = timezone.localtime()  # settings의 TIME_ZONE(Asia/Seoul) 기준 현재 시각

    # 월(1~12)로 계절 이름 지정 → write.html에서 날릴 이모지 종류 결정
    if now.month in (3, 4, 5):
        season = 'spring'   # 봄: 벚꽃잎 🌸
    elif now.month in (6, 7, 8):
        season = 'summer'   # 여름: 반딧불이 ✨
    elif now.month in (9, 10, 11):
        season = 'autumn'   # 가을: 단풍잎 🍁
    else:
        season = 'winter'   # 겨울: 눈송이 ❄️

    # 시각으로 낮·노을·밤 배경 CSS 클래스 지정
    if 7 <= now.hour < 17:
        time_theme = 'theme-day'      # 오전 7시~오후 4시: 밝은 낮
    elif 17 <= now.hour < 20:
        time_theme = 'theme-sunset'   # 오후 5시~7시: 노을
    else:
        time_theme = 'theme-night'    # 오후 8시~오전 6시: 밤

    return {'season': season, 'time_theme': time_theme}

def community_home(request):
    # 각 기능에서 로그인 여부와 작성자를 확인
    member = get_member(request)   # 로그인한 팀 회원
    # GET 주소에서 분류, 검색어와 검색 범위를 읽음
    category = request.GET.get('category', '')

    # 네 게시판 주제를 직접 요청하면 로그인 여부를 서버에서 검사
    # next는 현재 주소와 분류를 담아 로그인 성공 후 해당 목록으로 돌아감
    # if category in CATEGORIES and not request.user.is_authenticated:
    #     login_url = reverse('login')
    # 내 글'과 주제 선택도 팀 로그인 기준이며, login이라는 주소 이름은 없음
    if category in CATEGORIES and not member:
        login_url = reverse('member:login')
        next_query = urlencode({'next': request.get_full_path()})
        return redirect(f'{login_url}?{next_query}')

    query = request.GET.get('q', '').strip()
    search_field = request.GET.get('search_field', 'title')
    if search_field not in SEARCH_FIELDS:
        search_field = 'title'
    # mine = request.GET.get('mine') == '1' and request.user.is_authenticated
    mine = request.GET.get('mine') == '1' and member is not None

    # 최근에 등록한 글을 위에 놓고 조건에 맞으면 목록을 좁힘
    posts = CommunityPost.objects.order_by('-id')
    if category in CATEGORIES:
        posts = posts.filter(category=category)
    if query:
        if search_field == 'body':
            posts = posts.filter(body__icontains=query)
        elif search_field == 'all':
            # 제목과 본문 중 한 곳에라도 들어 있는 글을 찾음
            posts = posts.filter(Q(title__icontains=query) | Q(body__icontains=query))
        else:
            posts = posts.filter(title__icontains=query)
    if mine:
        posts = posts.filter(author=member)

    # 조건에 맞는 글을 다 걸러낸 뒤 10개씩 페이지를 나눔
    paginator = Paginator(posts, 10)
    posts = paginator.get_page(request.GET.get("page"))

    number = paginator.count - posts.start_index() + 1   # 이 페이지 첫 번호
    for post in posts:
        post.no = number
        number = number - 1

        # 게시글 목록, 검색 조건 및 로그인 회원 정보를 HTML에 전달
    context = {
        'categories': CATEGORIES,
        'category': category,
        'query': query,
        'search_field': search_field,
        'search_fields': SEARCH_FIELDS,
        'search_label': SEARCH_FIELDS[search_field],
        'posts': posts,
        'mine': mine,
        'member': member,
    }
    # 게시글 목록과 오른쪽 배너 정보를 커뮤니티 메인 화면에 전달
    return community_render(request, 'community/community.html', context)

def community_write(request):
    # 각 기능에서 로그인 여부와 작성자를 확인
    # 로그인 세션을 이용한 실제 작성자 정보 조회
    member = get_member(request)

    # 로그인한 회원이 작성한 글만 저장
    # 비로그인 회원의 게시글 작성 차단 및 로그인 화면 이동
    if not member:
        return redirect('member:login')

    if request.method == 'POST':
        category = request.POST.get('category')
        title = request.POST.get('title', '').strip()
        body = request.POST.get('body', '').strip()

        # 원본: ... len(title) <= 100 and len(body) <= 5000:
        # 설계도 제목이 200자
        if category in CATEGORIES and title and body and len(title) <= 200 and len(body) <= 5000:
            blocked = check_community_policy(request)
            if blocked:
                return blocked

            post = CommunityPost.objects.create(
                author=member, category=category, title=title, body=body
            )
            return redirect('community:community')

        # 검증에 실패해도 수정할 수 있도록 입력한 내용을 다시 전달
        # (기존 context는 그대로 두고) 계절·시간대 테마 값을 추가로 전달
        context = {'categories': CATEGORIES, 'error': '분류, 제목, 내용을 확인해 주세요.',
                'submitted_category': category, 'submitted_title': title, 'submitted_body': body}
        context.update(get_board_theme())   # ← 추가
        return community_render(request, 'community/write.html', context)

    # 글쓰기 화면 첫 열기 때도 테마 값을 전달
    write_context = {'categories': CATEGORIES}   # ← 기존 리턴문을 이 두 줄로 교체
    write_context.update(get_board_theme())      # ← 추가
    return community_render(request, 'community/write.html', write_context)

def community_post(request, pk):
    # 각 기능에서 로그인 여부와 작성자를 확인
    member = get_member(request)   # 로그인한 팀 회원
    # 댓글을 쓰기 전에 테스트회원으로 로그인 (비로그인, DEBUG=True일 때만)
    # 글 번호로 게시글을 찾아 본문과 댓글을 보여줌
    post = CommunityPost.objects.filter(id=pk).first()
    if not post:
        return community_render(request, 'community/post.html', status=404) # 없는 글

    error = None
    body = ''

    # 댓글 작성 요청 처리
    if request.method == 'POST':

        # 비로그인 회원의 댓글 작성 차단
        if not member:
            return redirect('member:login')

        body = request.POST.get('body', '').strip()

        if body and len(body) <= 300:
            blocked = check_community_policy(request)
            if blocked:
                return blocked

            # 작성자 칸에는 Member만 저장
            # 게시글 번호와 로그인 회원을 연결하여 댓글 저장
            CommunityComment.objects.create(
                post=post, author=member, body=body
            )

            # 댓글 저장 후 기존 게시글 상세 화면으로 이동
            return redirect('community:community_post', pk=pk)

        error = '댓글을 1자 이상 300자 이내로 입력해 주세요.'

    context = {
        'post': post,
        'comments': CommunityComment.objects.filter(post=post).order_by('id'),
        'comment_error': error,
        'submitted_comment': body,
        # 상세 화면이 로그인 여부를 판단해야 함
        'member': member,
    }
    return community_render(request, 'community/post.html', context)  # 글 상세 화면

# 게시글 작성자 본인의 게시글 수정 처리 함수
def community_edit(request, pk):

    # 로그인 세션을 이용한 실제 회원 정보 조회
    member = get_member(request)

    # 비로그인 회원의 게시글 수정 접근 차단
    if not member:
        return redirect('member:login')

    # 게시글 번호와 로그인 회원이 일치하는 게시글만 조회
    # 다른 회원의 게시글 수정 요청 차단
    post = get_object_or_404(
        CommunityPost,
        pk=pk,
        author=member
    )

    # 기존 게시글의 분류, 제목, 본문을 수정 화면의 초기값으로 지정
    category = post.category
    title = post.title
    body = post.body
    error = ''

    # 수정 완료 버튼을 누른 경우 입력 데이터 처리
    if request.method == 'POST':

        # 수정 화면에서 입력한 분류, 제목, 본문 조회
        category = request.POST.get('category')
        title = request.POST.get('title', '').strip()
        body = request.POST.get('body', '').strip()

        # 게시글 분류, 필수 입력값 및 최대 글자 수 검사
        if category in CATEGORIES and title and body and len(title) <= 200 and len(body) <= 5000:

            # 금지어 및 개인정보 노출 정책 위반 여부 검사
            blocked = check_community_policy(request)

            if blocked:
                return blocked

            # 기존 게시글의 분류 변경
            post.category = category

            # 기존 게시글의 제목 변경
            post.title = title

            # 기존 게시글의 본문 변경
            post.body = body

            # 새 게시글 생성이 아닌 기존 게시글 수정 내용 저장
            post.save()

            # 수정 완료 후 해당 게시글 상세 화면으로 이동
            return redirect('community:community_post', pk=pk)

        # 입력 조건을 만족하지 못한 경우 오류 메시지 지정
        error = '분류, 제목, 내용을 확인해 주세요.'

    # 기존 게시글 내용과 수정 화면 구분 정보를 HTML에 전달
    context = {
        'categories': CATEGORIES,
        'submitted_category': category,
        'submitted_title': title,
        'submitted_body': body,
        'error': error,
        'is_edit': True,
        'post': post,
    }

    # 기존 글쓰기 HTML을 수정 화면으로 재사용하고 오른쪽 배너 출력
    return community_render(request, 'community/write.html', context)

@require_POST
def community_comment_delete(request, pk, comment_id):
    # 각 기능에서 로그인 여부와 작성자를 확인
    # 로그인 세션을 이용한 실제 회원 정보 조회
    member = get_member(request)

    # 비로그인 회원의 댓글 삭제 요청 차단
    if not member:
        return redirect('member:login')

    # 로그인 회원이 댓글 작성자 또는 게시글 작성자인 경우에만 조회
    comment = get_object_or_404(
        CommunityComment,
        # Q(author=request.user) | Q(post__author=request.user),
        # 댓글 작성자나 글 작성자만 삭제할 수 있게 함
        Q(author=member) | Q(post__author=member),
        pk=comment_id,
        post_id=pk,
    )
    comment.delete()
    return redirect('community:community_post', pk=pk)


@require_POST
def community_post_delete(request, pk):
    # 각 기능에서 로그인 여부와 작성자를 확인
    member = get_member(request)   # 로그인한 팀 회원
    # 비로그인 시 로그인 페이지로 이동
    # 원본: if not request.user.is_authenticated:
    # 원본:     return redirect('/accounts/login/...')
    # 팀 로그인에서는 request.user가 항상 비로그인이고 /accounts/login/ 주소도 없음
    if not member:
        return redirect('member:login')

    # 글 작성자 본인 확인 후 게시글 가져오기
    # post = get_object_or_404(CommunityPost, pk=pk, author=request.user)
    # 본인 글인지 팀 회원으로 비교
    post = get_object_or_404(CommunityPost, pk=pk, author=member)

    # 게시글에 달린 댓글들을 먼저 삭제한 뒤 게시글 본문을 삭제 (에러 방지)
    CommunityComment.objects.filter(post=post).delete()
    post.delete()

    return redirect('community:community')
