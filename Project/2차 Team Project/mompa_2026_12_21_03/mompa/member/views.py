from django.shortcuts import render,redirect
from django.conf import settings
from django.contrib.auth.hashers import make_password, check_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import IntegrityError, transaction
from django.views.decorators.http import require_http_methods
from django.core.mail import send_mail
from django.http import JsonResponse
import string
import secrets
import time

from .models import Member

from . import invitations

RELATIONS = ('엄마', '아빠', '외할머니', '외할아버지', '친할머니', '친할아버지',
                '이모', '고모', '삼촌', '외삼촌', '직접 입력')

def signup_page(request, context=None):
    return render(request, 'signup.html', {
        'signup_types': Member.SIGNUP_TYPES, 'relations': RELATIONS,
        **(context or {}),
    })

@require_http_methods(['POST'])
def invite_check(request):
    # 아이 정보는 응답에 포함하지 않습니다.
    code = request.POST.get('invite_code', '').strip()
    if not invitations.is_connected():
        return JsonResponse({'valid': False, 'message': '가족 초대 기능이 아직 연결되지 않았습니다.'})
    valid = bool(code and invitations.is_valid(code))
    return JsonResponse({
        'valid': valid,
        'message': '확인되었습니다. 승인 후 아이 정보를 볼 수 있습니다.' if valid else '사용할 수 없는 초대코드입니다.',
    })


# 1. 로그인
def login(request):
    # 기존 로그인 상태 확인
    member_id = request.session.get('session_id')
    if member_id:
        # 실제 회원이 존재하면 로그인 상태 유지
        if Member.objects.filter(member_id=member_id, is_active=True).exists():
            return redirect('home:Member_id', member_id=member_id)

        # 삭제 또는 비활성화된 회원이면 세션 초기화
        request.session.flush()
    if request.method == 'GET':
        return render(request, 'login.html')
    elif request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')
        member = Member.objects.filter(email=email,is_active=True).first()

        if member and check_password(password, member.password):
            request.session.clear()
            request.session['session_id']=str(member.member_id)
            request.session['session_nickname']=member.nickname
            # 로그인 상태 30일 유지
            request.session.set_expiry(60 * 60 * 24 * 30)
            temp=1
        else:
            temp=0
        context={'temp':temp}
        return render(request,'login.html',context)

# 2. 로그아웃
def logout(request):
    request.session.clear()
    context={'temp':2}
    return render(request,'login.html',context)


# 3. 회원가입
@require_http_methods(['GET', 'POST'])
def signup(request):
    # 1. 회원가입 화면 접속
    if request.method=="GET":
        return signup_page(request)
    #2. 회원가입 정보 제출
    elif request.method=="POST":
        nickname = request.POST.get('nickname', '').strip()
        email_id = request.POST.get('email_id', '').strip()
        email_domain = request.POST.get('email_domain', '').strip().lower()
        email = email_id + '@' + email_domain
        password = request.POST.get('password', '')
        password_confirm = request.POST.get('password_confirm', '')

        # 가족 초대코드
        invite_code = request.POST.get('invite_code', '').strip()

        # 약관 동의 여부
        terms_agreed = request.POST.get('terms_agreed') == '1'
        age_confirmed = request.POST.get('age_confirmed') == '1'
        marketing_agreed = request.POST.get('marketing_agreed') == '1'

        # 3. 필수 입력값 확인
        if not nickname or not email_id or not email_domain or not password or not password_confirm:
            context = {'error': '필수 항목을 모두 입력해주세요.'}
            return signup_page(request, context)

        # 4. 입력값 길이 검사
        if len(nickname) > 50:
            context = {'error': '닉네임은 50자 이내로 입력해주세요.'}
            return signup_page(request, context)

        # 5. 비밀번호 일치 여부 확인
        if password != password_confirm:
            context = {'error': '비밀번호가 일치하지 않습니다.'}
            return signup_page(request, context)

        # 6. 이메일 형식 검사 : Django에서 제공하는 이메일 형식 검사 함수(validate_email)
        try:
            validate_email(email)
        except ValidationError:
            context = {'error': '올바른 이메일 형식을 입력해주세요.'}
            return signup_page(request, context)

        # 이메일 길이 검사
        if len(email) > 254:
            context = {'error': '이메일은 254자 이내로 입력해주세요.'}
            return signup_page(request, context)

        # 8. 비밀번호 보안 조건 검사
        try:
            validate_password(
                password,
                user=Member(email=email, nickname=nickname)
            )
        except ValidationError as e:
            context = {'error': ' '.join(e.messages)}
            return signup_page(request, context)

        # 9. 이메일 중복 확인
        if Member.objects.filter(email=email).exists():
            context = {'error': '이미 가입된 이메일입니다.'}
            return signup_page(request, context)

        # 10. 닉네임 중복 확인
        if Member.objects.filter(nickname=nickname).exists():
            context = {'error': '이미 사용 중인 닉네임입니다.'}
            return signup_page(request, context)

        # 11. 필수 약관 동의 확인
        if not terms_agreed:
            context = {'error': '서비스 이용약관에 동의해주세요.'}
            return signup_page(request, context)

        if not age_confirmed:
            context = {'error': '만 14세 이상 여부를 확인해주세요.'}
            return signup_page(request, context)

        # 가입 유형과 아이별 관계는 독립적으로 검사합니다.
        signup_type = request.POST.get('signup_type')
        if len(request.POST.getlist('signup_type')) != 1 or signup_type not in dict(Member.SIGNUP_TYPES):
            return signup_page(request, {'error': '가입 유형을 하나 선택해 주세요.'})

        relation = request.POST.get('relation', '')
        custom = request.POST.get('custom_relation', '').strip()
        if invite_code:
            if not invitations.is_connected():
                return signup_page(request, {'error': '가족 초대 기능이 아직 연결되지 않았습니다.'})
            if len(request.POST.getlist('relation')) != 1 or relation not in RELATIONS:
                return signup_page(request, {'error': '아이와의 관계를 하나 선택해 주세요.'})
            if relation == '직접 입력':
                if not custom or len(custom) > 30 or custom == '직접 입력':
                    return signup_page(request, {'error': '관계를 1~30자로 입력해 주세요.'})
                relation = custom
            elif custom:
                return signup_page(request, {'error': '관계를 하나만 입력해 주세요.'})
        elif relation or custom:
            return signup_page(request, {'error': '초대코드를 확인해 주세요.'})

        # 13. 이메일 인증 완료 여부 확인
        if request.session.get('verified_email') != email:
            context = {'error': '이메일 인증을 완료해주세요.'}
            return signup_page(request, context)

        # 14. 비밀번호 해시 처리
        hashed_password = make_password(password)

        # 15. 회원정보 DB 저장
        try:
            # 초대가 만료되면 회원 저장도 함께 취소합니다.
            with transaction.atomic():
                member = Member.objects.create(
                    email=email, password=hashed_password, nickname=nickname, signup_type=signup_type,
                    terms_agreed=terms_agreed, age_confirmed=age_confirmed, marketing_agreed=marketing_agreed)
                if invite_code:
                    invitations.request_access(member, invite_code, relation)
        except invitations.InvalidInvite:
            return signup_page(request, {'error': '사용할 수 없는 초대코드입니다.'})
        except IntegrityError:
            context = {'error': '회원정보 저장에 실패했습니다. 중복 정보를 확인해주세요.'}
            return signup_page(request, context)

        # 16. 회원가입 성공 → 로그인 페이지 이동
        return redirect('member:login')


# 4. 닉네임 실시간 중복 확인
@require_http_methods(['GET'])
def nickname_check(request):

    # 1. 사용자가 입력한 닉네임 가져오기
    nickname = request.GET.get('nickname', '').strip()

    # 2. 빈 문자열 검사
    if not nickname:
        return JsonResponse({'temp': 0,'message': '닉네임을 입력해주세요.'})

    # 3. 닉네임 길이 검사
    if len(nickname) > 50:
        return JsonResponse({'temp': 0,'message': '닉네임은 50자 이내로 입력해주세요.'})

    # 4. DB에서 닉네임 중복 확인
    if Member.objects.filter(nickname=nickname).exists():
        return JsonResponse({'temp': 0,'message': '이미 사용 중인 닉네임입니다.'})

    # 5. 사용 가능한 닉네임
    return JsonResponse({'temp': 1,'message': '사용 가능한 닉네임입니다.'})


# 5. 이메일 전송
@require_http_methods(['POST'])
def emailsend(request):
    # 1. email 주소
    email = request.POST.get('email', '').strip()

    # 2. 네이버 인증키, 보내는 주소 가져오기
    naver_email = settings.EMAIL_HOST_USER

    # 3. 인증키난수생성
    chars = string.digits + string.ascii_lowercase          #0-9문자열 + a-z까지 문자열
    verification_code = "".join(secrets.choice(chars) for _ in range(10))


    # 4. 이메일내용 - 글자로 이메일발송
    sendEmail = naver_email
    content = f'이메일 확인 인증키 : {verification_code}'
    print(verification_code)
    # 5. 이메일 발송
    send_mail(
        subject='[mompa] 이메일 인증번호',
        message=content,
        from_email=sendEmail,
        recipient_list=[email],
        fail_silently=False,
    )

    # 6. 이전 인증 완료 상태 초기화
    request.session.pop('verified_email', None)
    request.session.pop('verified_until', None)

    # 7. 인증번호와 이메일 저장
    request.session['session_e_key'] = verification_code
    request.session['session_email'] = email

    # 8. 인증번호 만료시간 설정 (5분)
    request.session['expire_time'] = time.time() + (60 * 5)

    # 9. 인증 실패 횟수 초기화
    request.session['fail_count'] = 0

    # 10. 발송 결과 반환
    context = {'temp': 1,'expire_time': request.session['expire_time'],
    'server_time': time.time()}
    return JsonResponse(context)



# 6. 이메일전송 후 인증키확인
def verification_code(request):
    # 1. 사용자가 입력한 인증번호
    email_key = request.POST.get('verification_code', '').strip()

    # 2. 인증번호 입력값과 세션 정보 가져오기
    verification_code = request.session.get('session_e_key')
    email = request.session.get('session_email')
    expire_time = request.session.get('expire_time', 0)     #인증 번호 만료 시간 설정
    fail_count = request.session.get('fail_count', 0)       #인증 실패 횟수

    # print(f'데이터확인:{email},{verification_code}')

    # 3. 인증번호 발송 여부 확인
    if not verification_code or not email:
        context = {'temp': 0, 'message': '인증번호를 먼저 발송해주세요.'}
        return JsonResponse(context)

    # 4. 인증번호 유효시간 검사
    if time.time() >= expire_time:
        context = {'temp': 0, 'message': '인증시간이 만료되었습니다.'}
        return JsonResponse(context)

    # 5. 인증 실패 횟수 검사
    if fail_count >= 5:
        context = {'temp': 0, 'message': '인증번호를 다시 발송해주세요.'}
        return JsonResponse(context)

    # 6. 인증번호 비교
    if email_key==verification_code:
        # 인증 완료 이메일 저장
        request.session['verified_email'] = email
        # 인증 완료 상태의 만료시간 저장
        request.session['verified_until'] = expire_time
        # 사용한 인증번호 삭제
        request.session.pop('session_e_key', None)

        context = {'temp':1, 'message': '이메일 인증이 완료되었습니다.'}
    else:
        # 인증 실패 횟수 1 증가
        request.session['fail_count'] = fail_count + 1
        context = {'temp':0,'message': '인증번호가 일치하지 않습니다.'}

    return JsonResponse(context)
