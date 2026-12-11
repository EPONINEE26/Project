from django.shortcuts import render

# Create your views here.
def test2 (request):
    return render(request,'test2.html')


def care_support(request):
    return render(request, 'care/support.html')


def care_clinics(request):
    return render(request, 'care/clinics.html')


def care_faq(request):
    if request.method == 'POST':
        # 질문 입력란으로 받은 글에서 안내할 주제 선택
        question = request.POST.get('question')
        if question and ('병원' in question or '야간' in question or '휴일' in question):
            context = {'topic': 'clinics'}
        elif question and ('발달' in question or '검진' in question):
            context = {'topic': 'development'}
        elif question and ('이유식' in question or '수유' in question):
            context = {'topic': 'guide'}
        elif question and ('상담' in question or '지원' in question):
            context = {'topic': 'support'}
        else:
            context = {'topic': 'unknown'}
        return render(request, 'care/faq.html', context)
    return render(request, 'care/faq.html')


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


def care_guide(request):
    return render(request, 'care/guide.html')



def care_status(request):
    # 아기 상태 화면 표시
    return render(request, 'care/status.html')


def care_records(request):
    # 돌봄 기록 화면 표시
    return render(request, 'care/records.html')


def care_predictions(request):
    # 수면·배변·수유 정보 화면 표시
    return render(request, 'care/predictions.html')


def care_community(request):
    # 육아 커뮤니티 화면 표시
    return render(request, 'care/community.html')


def care_account(request):
    # 하루안아 계정 화면 표시
    return render(request, 'care/account.html')


def care_notifications(request):
    # 시안의 알림 아이콘에서 안내 화면으로 이동
    return render(request, 'care/notifications.html')


def home(request):
    # 기존 /test1/ 주소에서도 앱 홈 표시
    return render(request, 'test2.html')
