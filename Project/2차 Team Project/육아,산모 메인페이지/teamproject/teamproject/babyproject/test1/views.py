from django.shortcuts import render

def home(request):
    # /test1/ 주소에서도 아기케어·상담 홈 화면 표시
    return render(request, 'test2.html')

def test2(request):
    # test1/templates/test2.html에 있는 아기케어·상담 화면 표시
    return render(request, 'test2.html')

def care_detail(request):
    # 앱 홈에서 누른 메뉴를 주소의 topic 값으로 확인
    topic = request.GET.get('topic')

    if topic == 'status':
        title = '아기 상태'
        message = '수유 시각과 양, 수면 시간, 체온과 컨디션을 기록하는 메뉴입니다.'
    elif topic == 'records':
        title = '돌봄 기록'
        message = '날짜별 수유·수면·배변 기록을 확인하는 메뉴입니다.'
    elif topic == 'predictions':
        title = '수면·수유·배변 예측'
        message = '생활 기록을 바탕으로 예상 시간을 확인하는 메뉴입니다.'
    elif topic == 'development':
        title = '발달체크'
        message = '검진 전에 아기의 움직임, 소통, 놀이에서 관찰한 내용을 정리해 보세요.'
    elif topic == 'support':
        title = '상담 기관'
        message = '지역 육아 지원과 부모 상담 기관을 확인할 수 있습니다.'
    elif topic == 'clinics':
        title = '소아진료'
        message = '야간·휴일 소아진료기관을 조회할 수 있습니다.'
    elif topic == 'faq':
        title = '육아상담 안내'
        message = '부모 상담과 지역 육아 지원은 상담 기관 메뉴에서 확인할 수 있습니다.'
    else:
        title = '아기케어·상담'
        message = '앱 홈에서 확인할 항목을 선택하세요.'

    # 선택한 메뉴의 제목과 내용을 상세 HTML에 전달
    context = {'topic': topic, 'title': title, 'message': message}
    return render(request, 'care_detail.html', context)