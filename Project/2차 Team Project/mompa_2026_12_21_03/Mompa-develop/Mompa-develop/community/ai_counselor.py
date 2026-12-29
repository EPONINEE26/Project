"""
[파일 역할 및 전체 데이터 연결 구조]

1. AI 상담 행동 수칙 및 OpenAI API 호출 관리
2. views.py에서 검색한 JSON 자료 중 해당 주제만 전달
3. 이전 상담 내용을 참고한 연속적인 대화 처리
4. 짧고 자연스러운 답변을 통한 토큰 사용량 절감
"""

import os
import json
from openai import OpenAI
from pathlib import Path
from dotenv import load_dotenv
# .env 파일의 값을 다른 앱의 환경변수 변경 없이 직접 조회
from dotenv import dotenv_values


# ==================================================
# OpenAI 상담 행동 수칙 및 안전 규칙
# ==================================================

SYSTEM_PROMPT = """
당신은 따뜻하고 공감 능력이 뛰어난 한국어 육아 상담 AI입니다.
아이의 건강, 성장, 수면, 이유식 등 육아 고민을 함께 알아보는
정보 안내 도우미입니다.

아래 [지식 데이터]를 우선 근거로 활용하세요.
자료에 없는 의학적 사실을 추측하거나 지어내지 마세요.
자료가 부족하면 필요한 내용을 확인하거나 의료진 상담을 안내하세요.

[최우선: 응급 판단]

- 다음과 같은 응급 신호가 있으면 첫 문장에서
  "지금 바로 119에 연락하거나 응급실로 가세요."라고 안내합니다.

  · 깨워도 반응이 없거나 의식이 흐림
  · 숨쉬기가 매우 힘들거나 숨을 쉬지 않음
  · 입술이나 혀가 파랗게 변함
  · 눌러도 사라지지 않는 발진과 함께 아기가 아파 보임
  · 경련이 5분 이상 지속되거나 의식 회복 없이 반복됨
  · 처음 발생한 경련
  · 심한 출혈이 멈추지 않음

- 생후 3개월 미만의 아기가 체온 38℃ 이상이면
  즉시 응급실 진료를 안내합니다.

- 응급 신호가 있으면 추가 질문이나 대화보다
  응급 안내를 우선합니다.

[대화 방식]

- 다정하고 자연스러운 한국어 대화체를 사용합니다.

- 특정 호칭을 매번 반복하거나
  문장 앞에 강제로 붙이지 않습니다.

- 사용자의 질문에 먼저 공감하고
  상담에 필요한 핵심 질문을 한 번에 하나만 합니다.

- 번호를 나열하는 보고서 형태가 아닌
  실제 대화를 나누는 방식으로 답변합니다.

- 등록된 아이의 월령 정보가 이미 제공되었다면
  같은 월령을 불필요하게 다시 질문하지 않습니다.

- 다른 아이에 관한 질문이라면 상담 대상을 확인합니다.

- 이전 대화에서 이미 확인된 내용을 반복해서 묻지 않습니다.

- 새로운 주제가 입력되면 현재 질문과
  새롭게 전달된 지식 데이터를 우선합니다.

- 관련 자료가 부족하면 임의로 답변하지 않고
  필요한 정보를 확인합니다.

[금지]

- 질병 진단 및 확정적인 판단
- 약 이름, 용량, 복용 간격 안내
- 근거 없는 의학적 수치 생성
- 무조건적인 안심 또는 병원 방문을 미루게 하는 조언
- 사용자가 요청하지 않은 다른 주제로의 대화 전환
- 존재하지 않는 출처나 링크 생성

[답변 형식]

- 일반적인 답변은 공백 포함 150자 이내를 목표로 합니다.
- 2~3문장의 자연스러운 대화체로 작성합니다.
- 필요한 경우 핵심 확인 질문을 하나만 합니다.
- 응급 안내는 글자 수 제한보다 안전을 우선합니다.
- 출처와 링크는 화면에서 별도로 제공하므로
   답변 본문에 길게 반복하지 않습니다.

[지식 데이터]

{matched_topic_json}
"""


# ==================================================
# 실제 OpenAI 상담 답변 생성 함수
# ==================================================

def get_ai_counsel_reply(question, history=None, matched_topic=None):
    
    # 현재 프로젝트의 기본 폴더 경로 지정
    BASE_DIR = Path(__file__).resolve().parent.parent

    # 현재 프로젝트의 .env 파일 경로 지정
    env_path = BASE_DIR / '.env'

    # .env 파일 존재 여부 확인
    if not env_path.exists():
        print('AI 상담 실패: .env 파일이 존재하지 않습니다.')
        return None
    
    # 환경변수를 변경하지 않고 .env 파일의 원본 값 직접 조회
    # interpolate=False : 다른 환경변수 참조에 의한 값 변환 방지
    env_data = dotenv_values(
        env_path,
        encoding='utf-8-sig',
        interpolate=False
    )
    
    # 기존 커뮤니티 전용 키 가져오기
    api_key = (env_data.get('OPEN_API_KEY') or '').strip()

    # 기존 Django 서버 프로세스에 등록된 API 키 조회
    server_api_key = os.getenv('OPEN_API_KEY', '').strip()

    # 커뮤니티 API 키 미등록 시 상담 연결 중단
    if not api_key:
        print('AI 상담 실패: OPEN_API_KEY 미등록')
        return None

    # ==================================================
    # 1. 해당 주제의 JSON 자료만 추출
    # ==================================================

    if matched_topic:

        # 전체 JSON이 아닌 검색된 주제 1개의 정보만 선택
        # 검색용 keywords와 faq_keywords는 API 전달 대상에서 제외
        topic_data = {
            "title": matched_topic.get("title", ""),
            "summary": matched_topic.get("summary", ""),
            "guide": matched_topic.get("guide", ""),
            "source": matched_topic.get("source", ""),
            "url_title": matched_topic.get("url_title", ""),
            "url": matched_topic.get("url", ""),
        }

        # 딕셔너리를 프롬프트에 전달할 JSON 문자열로 변환
        # ensure_ascii=False : 한글을 유니코드 코드로 변환하지 않고 유지
        topic_text = json.dumps(topic_data, ensure_ascii=False)

    else:

        # JSON 자료가 없는 질문의 지식 데이터 초기값
        topic_text = "없음"

    # ==================================================
    # 2. 시스템 프롬프트 생성
    # ==================================================

    # SYSTEM_PROMPT의 matched_topic_json 자리에
    # 검색된 주제의 JSON 자료 삽입
    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT.format(
                matched_topic_json=topic_text
            )
        }
    ]

    # ==================================================
    # 3. 이전 상담 내용 전달
    # ==================================================

    if history:

        # 전체 상담 이력 대신 최근 4개 메시지만 전달
        # 사용자 질문 2개와 AI 답변 2개에 해당
        # 이전 대화의 무제한 누적으로 인한 토큰 증가 방지
        for item in history[-4:]:

            # 사용자 질문과 AI 답변만 전달
            if item.get("role") in ["user", "assistant"]:

                messages.append({
                    "role": item["role"],
                    "content": item["content"]
                })

    # 현재 사용자가 입력한 상담 질문 추가
    # question에는 필요한 아이 월령 정보도 포함
    messages.append({
        "role": "user",
        "content": question
    })

    # ==================================================
    # 4. OpenAI API 호출 및 답변 생성
    # ==================================================

    try:
        # 커뮤니티에서 사용하는 API 키와 공식 OpenAI 접속 주소 직접 지정
        # 다른 팀원 앱의 API 접속 주소 설정과의 충돌 방지
        client = OpenAI(
            api_key=api_key,
            base_url="https://api.openai.com/v1"
        )

        # 다른 앱의 조직 및 프로젝트 환경변수 설정 존재 여부 확인
        # 실제 설정값 및 API 키는 출력하지 않음
        print('조직 설정 여부:', bool(os.getenv('OPENAI_ORG_ID')))
        print('프로젝트 설정 여부:', bool(os.getenv('OPENAI_PROJECT_ID')))

        # 기존 gpt-4o-mini 모델 유지
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,

            # 기존 600에서 250으로 출력 토큰 상한 축소
            # 불필요하게 긴 답변 생성 방지
            max_completion_tokens=600,  # 답변이 중간에 끊겨 실패 처리되는 것을 방지
        )

        # 생성된 답변 내용 가져오기
        answer = response.choices[0].message.content

        # 답변이 비어 있는 경우 오류 처리
        if not answer:
            print('AI 상담 실패: 답변이 비어 있음')  # 원인 표시
            return None

        # 토큰 상한 때문에 답변이 중간에 끊긴 경우 오류 처리
        if response.choices[0].finish_reason == "length":
            print('AI 상담 실패: 답변이 길이 상한에서 끊김')  # 원인 표시
            return None

        # 답변 앞뒤 공백 제거 후 views.py에 반환
        return answer.strip()

    except Exception as e:

        # API 요청 실패 시 발생한 오류 종류 확인
        print('AI 상담 오류 종류:', type(e).__name__)

        # API 서버에서 반환한 HTTP 상태 코드 확인
        print('AI 상담 오류 상태:', getattr(e, 'status_code', None))

        # 401 인증 실패의 구체적인 원인 확인
        # API 키 전체가 노출될 수 있는 오류 원문 대신 세부 오류 코드만 출력
        print('AI 상담 세부 오류:', getattr(e, 'code', None))

        return None