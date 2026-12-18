# 하루안아 앱 연결 코드 설명서 (Haruanah_Community_5, 2026-12-18)

## 1. 앱 등록: babyproject/settings.py
```python
'home',
'community.apps.CommunityConfig',
'member',                      # [추가] 회원 앱
LOGIN_URL = '/accounts/login/' # 로그인이 필요할 때 이동
```

## 2. 주소 연결: babyproject/urls.py
```python
path('accounts/', include('member.urls')),     # 회원가입, 로그인, 로그아웃
path('', include('home.urls')),                # 홈
path('community/', include('community.urls')), # 커뮤니티
```

## 3. 회원 기능: member/views.py
| 코드 | 의미 |
|---|---|
| filter().exists() | 아이디 중복 확인 |
| create_user() | 비밀번호를 암호화해 저장 |
| authenticate() | 아이디, 비밀번호 확인 |
| login(), logout() | 로그인 상태 저장, 삭제 |
| safe_next() | 외부 사이트 이동 차단 |

## 4. 커뮤니티와 로그인 연결
`request.user`로 회원을 확인하고 글·댓글·메모의 `author`에 저장합니다.
```python
if not request.user.is_authenticated:
    return redirect('/accounts/login/?next=/community/write/')
```

## 5. 홈의 "더보기"
`home/templates/home/index.html`
```django
<a href="{% url 'community:community' %}">더보기 ›</a>
```

## 6. 공통 화면 사용
```django
{% extends "home/base.html" %}
{% block content %}
  담당 앱 본문
{% endblock %}
```
헤더, 오른쪽 영역, 푸터가 함께 표시됩니다. 케어 화면의 본문 블록 이름은 `care_content`입니다.

## 7. 새 앱 연결 순서
1. `INSTALLED_APPS`에 추가합니다.
2. 앱의 `urls.py`를 만들고 `babyproject/urls.py`에서 `include`합니다.
3. 템플릿에서 `home/base.html`을 상속합니다.
4. 공통 메뉴의 `#`을 새 주소로 바꿉니다.

## 8. 아이 정보 연결
화면에 `child`(name, days, height, weight), `summary`(sleep, feed, diaper, food)를 전달하면 표시됩니다. 모든 화면에 전달하는 방법은 아이 정보 앱 구조를 확인한 뒤 정해야 합니다.
