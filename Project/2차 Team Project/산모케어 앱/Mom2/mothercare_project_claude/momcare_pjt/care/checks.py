# momcare_pjt/care/checks.py : 체크 결과 계산 함수 모음 (장고 없이 파이썬만 사용)
# 추가: 점수 구간은 이 프로젝트 자체 기준이며 진단 기준이 아님 (임상 기준은 확인 필요)

# 산후우울 자가체크 질문 9개 (자체 작성 문항, 0~3점)
DEPRESSION_QUESTIONS = [
    '지난 7일 동안 즐거운 일에도 흥미나 재미를 느끼기 어려웠다',
    '지난 7일 동안 기분이 가라앉거나 슬프게 느껴졌다',
    '지난 7일 동안 뚜렷한 이유 없이 불안하거나 걱정이 심했다',
    '지난 7일 동안 잠잘 수 있는 상황에서도 잠들기 어려웠다',
    '지난 7일 동안 아기를 돌보는 일이 지나치게 부담스럽게 느껴졌다',
    '지난 7일 동안 이유 없이 눈물이 났다',
    '지난 7일 동안 스스로를 탓하는 생각이 자주 들었다',
    '지난 7일 동안 집중하거나 결정을 내리기 어려웠다',
    '지난 7일 동안 나 자신을 해치고 싶다는 생각이 들었다',
]

# 선택지 (점수, 글자)
DEPRESSION_CHOICES = [
    (0, '전혀 없음'),
    (1, '며칠'),
    (2, '절반 정도'),
    (3, '거의 매일'),
]


def depression_result(answers):
    # answers : 점수 9개가 들어있는 리스트
    total = 0
    for a in answers:
        total = total + a
    risk_self = False
    if answers[8] > 0:          # 9번 문항(자해 생각)이 0보다 크면 위기 안내
        risk_self = True

    if total <= 8:
        level = '낮음'
        msg = '현재 응답 기준으로 점수가 낮은 편입니다. 몸과 마음의 변화가 계속되면 다시 체크해 보세요.'
    elif total <= 17:
        level = '중간'
        msg = '힘든 증상이 어느 정도 있는 편입니다. 가족이나 보건소, 정신건강복지센터와 이야기해 보세요.'
    else:
        level = '높음'
        msg = '힘든 증상이 많은 편입니다. 가까운 시일 안에 전문 상담이나 진료를 받는 것을 권합니다.'
    return total, level, msg, risk_self


# 산모 상태 체크 항목
URGENT_SYMPTOMS = [
    '숨쉬기 어렵거나 가슴이 아프다',
    '경련이 있었거나 의식이 흐려진다',
    '1시간 안에 패드가 흠뻑 젖을 정도로 출혈이 많다',
    '심한 두통과 함께 시야가 흐리거나 눈앞이 번쩍인다',
]

CAUTION_SYMPTOMS = [
    '체온이 38도 이상이다',
    '두통이 계속된다',
    '한쪽 다리가 붓고 아프거나 열감이 있다',
    '오로(질 분비물)에서 심한 냄새가 난다',
    '제왕절개나 회음부 상처가 붉고 아프거나 진물이 난다',
    '소변 볼 때 통증이 있다',
    '한쪽 유방이 붉고 아프며 열감이 있다',
    '잠을 거의 자지 못하는 날이 계속된다',
]


def body_result(urgent_list, caution_list, pain):
    # urgent_list, caution_list : 체크한 항목 글자 리스트, pain : 통증 정도 글자
    urgent_count = len(urgent_list)
    caution_count = len(caution_list)
    if pain == '심함':
        caution_count = caution_count + 1

    if urgent_count > 0:
        level = '즉시 도움 필요'
        msg = '응급 증상이 체크되었습니다. 119에 연락하거나 가까운 응급실에 바로 가세요.'
    elif caution_count > 0:
        level = '의료진 상담 권장'
        msg = '확인이 필요한 증상이 있습니다. 진료받은 병원이나 가까운 의료기관에 상담하세요.'
    else:
        level = '일반 관찰'
        msg = '체크된 위험 증상이 없습니다. 증상이 생기거나 걱정되면 다시 체크하세요.'
    score = urgent_count + caution_count
    return score, level, msg
