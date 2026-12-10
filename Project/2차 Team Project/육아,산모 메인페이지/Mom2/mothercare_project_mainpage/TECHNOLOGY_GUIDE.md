# MomCare 산모 케어 웹사이트 기술·파일 설명서

이 문서는 MomCare 프로젝트에서 어떤 프로그램과 언어가 사용되었는지, 각 기술이 어느 파일에서 어떤 일을 하는지, 산모 케어 서비스에서 왜 필요한지를 설명합니다. 코드를 처음 배우는 사람도 프로젝트 전체 흐름을 따라갈 수 있도록 실제 파일 이름을 기준으로 정리했습니다.

---

## 1. 전체 구조를 먼저 이해하기

MomCare는 **웹 브라우저에서 사용하는 산모 케어 웹사이트**입니다. 사용자가 화면에서 상태를 입력하면 JavaScript가 서버에 데이터를 보내고, Django/Python이 그 요청을 처리합니다. 필요한 기록은 SQLite 데이터베이스에 저장되고, 저장된 여러 기록의 평균은 pandas가 계산합니다. AI 질문 상담은 OpenAI API 키가 있을 때 OpenAI를 사용하고, 키가 없거나 연결이 실패해도 기본 안내 문구가 나오도록 만들어져 있습니다.

전체 흐름은 다음과 같습니다.

```text
사용자 브라우저
    ↓  버튼 클릭·입력
HTML 화면 + CSS 디자인 + JavaScript 동작
    ↓  fetch()로 JSON 요청
Django URL → Python views.py
    ↓
Django Model/ORM → SQLite(SQL 데이터베이스)
    ↓
pandas 통계 계산 또는 OpenAI 상담 요청
    ↓
JSON 응답 → JavaScript가 화면에 결과 표시
```

이 구조의 의미는 화면과 데이터 처리를 나누는 것입니다. 화면은 사용자가 보기 쉽게 만들고, 서버는 저장·계산·안전한 응답을 담당합니다. 그래서 나중에 화면을 바꾸더라도 저장 기능을 다시 만들 필요가 적고, 데이터베이스를 바꾸더라도 화면 구조를 모두 다시 만들 필요가 없습니다.

---

## 2. 사용된 프로그램과 기술 한눈에 보기

| 기술 또는 프로그램 | 실제 사용 위치 | 주된 역할 | 산모 케어 서비스에서의 의미 |
|---|---|---|---|
| Python | `manage.py`, `settings.py`, `views.py`, `models.py` | 서버와 데이터 처리 | 산모 기록 저장, 결과 계산, 상담 API 처리 |
| Django | `momcare/`, `momcare_app/` 전체 | Python 웹 프레임워크 | 웹 주소, 화면, API, 데이터베이스를 연결 |
| SQLite | `momcare.sqlite3` | SQL 데이터베이스 | 상태 체크, 자가체크, 게시글 기록 저장 |
| SQL | Django가 SQLite에 전달 | 데이터 저장·조회 언어 | 산모 기록을 날짜별로 보관하고 다시 조회 |
| pandas | `momcare_app/views.py`의 `summary()` | 표 형태 데이터 평균 계산 | 최근 산모 상태의 평균과 회복 리듬 계산 |
| JavaScript | `momcare/static/js/app.js` | 브라우저 상호작용 | 버튼, 자가체크, 상담 요청, 글쓰기 동작 |
| HTML | `momcare/templates/index.html` | 화면의 뼈대 | 홈, 상담, 자가체크, 기관, 커뮤니티 영역 구성 |
| CSS | `momcare/static/css/style.css` | 화면 디자인 | 따뜻한 색상, 카드, 모바일 반응형 화면 |
| JSON | HTML 초기 데이터, API 요청·응답 | 데이터 전달 형식 | 브라우저와 Python 서버 사이의 약속된 형식 |
| OpenAI Python 라이브러리 | `views.py`의 `ai_consult()` | AI 답변 생성 | 산모 질문에 쉬운 말로 참고 답변 제공 |
| Docker | `Dockerfile` | 실행 환경 포장 | 다른 컴퓨터나 서버에서도 같은 방식으로 실행 |
| Git | 프로젝트 저장소 | 버전 관리 | 구현 과정을 저장하고 이전 상태로 복구 |

---

## 3. Python은 어디에 사용되었나?

### 사용 파일

- `manage.py`
- `momcare/settings.py`
- `momcare/urls.py`
- `momcare/wsgi.py`
- `momcare_app/models.py`
- `momcare_app/views.py`

### Python의 역할

Python은 MomCare의 **서버 쪽 프로그램**입니다. 사용자가 상태 체크 저장 버튼을 눌렀을 때 실제로 데이터를 저장하고, 자가체크 점수를 계산하고, 커뮤니티 글을 데이터베이스에 넣는 역할을 합니다.

예를 들어 사용자가 수면 점수 4, 식사 점수 4, 기분 점수 3을 선택하면 JavaScript가 서버로 값을 보냅니다. Python은 이 값을 받아서 범위를 확인하고, 회복 리듬을 계산한 뒤, 데이터베이스에 저장합니다.

```python
values = {key: _safe_number(body.get(key))
          for key in ["sleep", "meal", "mood", "pain", "energy"]}
```

이 코드는 입력값을 한 번에 정리하는 부분입니다. `_safe_number()` 함수는 숫자가 아니거나 범위를 벗어난 값이 들어오지 않도록 1부터 5 사이로 제한합니다.

### 산모 케어에서의 의미

사용자가 입력한 기록을 화면에서만 잠깐 보여주는 것이 아니라 서버에서 저장하므로, 나중에 최근 상태를 다시 조회하거나 추세를 계산할 수 있습니다. 즉, 단순한 설문 화면이 아니라 **기록이 쌓이는 케어 서비스**가 됩니다.

### 학습 포인트

Python에서 먼저 이해할 부분은 다음 네 가지입니다.

1. 변수: `question`, `score`, `wellness`처럼 값을 담습니다.
2. 함수: `_safe_number()`, `_fallback_answer()`처럼 반복 작업을 묶습니다.
3. 조건문: 점수에 따라 다른 안내 문구를 보여줍니다.
4. 딕셔너리와 리스트: JSON 데이터를 다루는 데 사용합니다.

---

## 4. Django는 어디에 사용되었나?

Django는 Python으로 웹사이트를 만들 때 사용하는 **웹 프레임워크**입니다. 웹 프레임워크는 주소 연결, HTML 화면 제공, 데이터베이스 연결 같은 반복 작업을 정리해주는 도구입니다.

### `manage.py`: Django 실행 도구

`manage.py`는 Django 프로젝트를 실행하고 관리하는 시작 파일입니다.

```bash
python3 manage.py migrate
python3 manage.py runserver 0.0.0.0:3000
```

- `migrate`: 데이터베이스에 필요한 테이블을 생성합니다.
- `runserver`: 개발용 웹 서버를 실행합니다.

### `momcare/settings.py`: 프로젝트 환경 설정

이 파일에는 다음 정보가 들어 있습니다.

- 사용할 Django 앱 목록
- 사용할 데이터베이스 종류와 위치
- HTML 템플릿 폴더 위치
- CSS·JavaScript·이미지 파일 위치
- 한국어와 서울 시간대 설정

현재 데이터베이스는 별도 서버 없이 사용할 수 있는 SQLite로 설정되어 있습니다. 초급 학습 단계에서 구조를 이해하기에 적합합니다.

### `momcare/urls.py`: 웹 주소 연결

사용자가 주소를 요청했을 때 어느 Python 함수가 처리할지 연결합니다.

| 주소 | 연결 함수 | 의미 |
|---|---|---|
| `/` | `home()` | MomCare 첫 화면 |
| `/api/checkins` | `checkins()` | 산모 상태 저장·조회 |
| `/api/summary` | `summary()` | 평균 상태 요약 |
| `/api/epds` | `epds()` | 마음 자가체크 결과 저장 |
| `/api/posts` | `posts()` | 커뮤니티 글 조회·작성 |
| `/api/ai-consult` | `ai_consult()` | AI 상담 답변 |
| `/manus-routes.json` | `route_manifest()` | 웹 프로젝트의 화면 경로 안내 |

여기서 `/api/`는 화면 HTML이 아니라 **데이터만 주고받는 주소**라는 뜻입니다.

### `views.py`: 요청을 처리하는 곳

사용자가 보내는 요청을 받아 실제 일을 하는 파일입니다. 예를 들어 `checkins()`는 상태 체크 데이터를 받고, `_safe_number()`로 값의 범위를 확인하고, `CheckIn.objects.create()`로 저장합니다.

Django를 사용하면 웹 주소와 Python 함수를 연결하는 규칙이 정리됩니다. 따라서 주소가 많아져도 기능을 관리하기 쉽습니다.

---

## 5. SQL과 SQLite는 어떻게 사용되었나?

### SQL이란?

SQL은 데이터베이스에 데이터를 저장하거나 조회할 때 사용하는 언어입니다. 예를 들면 다음과 같은 작업입니다.

- 산모의 오늘 상태 저장
- 최근 14개 체크인 기록 조회
- 게시글과 댓글 조회
- 자가체크 결과 저장

이번 프로젝트에서는 SQL 문장을 직접 많이 작성하지 않고 **Django ORM**을 사용했습니다. ORM은 Python 코드로 작성한 명령을 SQL로 바꾸어주는 기능입니다.

```python
CheckIn.objects.create(
    sleep=4,
    meal=4,
    mood=3,
    pain=2,
    energy=4,
)
```

위 코드는 데이터베이스 관점에서는 `INSERT`와 비슷한 저장 작업입니다.

```python
CheckIn.objects.values("sleep", "meal", "mood", "pain", "energy")[:14]
```

위 코드는 SQL의 `SELECT`와 비슷한 조회 작업입니다.

### 실제 데이터 모델

`momcare_app/models.py`에는 네 개의 데이터 모델이 있습니다.

#### `CheckIn`

수면, 식사, 기분, 통증, 기운, 메모, 저장 시간을 보관합니다. 산모가 자신의 회복 상태를 날짜별로 기록하는 테이블입니다.

#### `EpdsResult`

자가체크 점수, 위기 신호 여부, 결과 라벨, 저장 시간을 보관합니다. 자가체크 결과를 나중에 확인할 수 있는 구조입니다.

#### `CommunityPost`

닉네임, 카테고리, 제목, 내용, 공감 수, 작성 시간을 보관합니다. 산모 커뮤니티 게시글에 해당합니다.

#### `Comment`

특정 게시글에 연결된 댓글입니다. `ForeignKey`를 사용해 “어떤 댓글이 어떤 글에 속하는지”를 연결합니다.

### 산모 케어에서의 의미

산모의 컨디션은 하루만 보고 판단하기보다 여러 날의 기록을 함께 보는 것이 도움이 됩니다. 데이터베이스는 이 기록을 잃지 않고 보관하는 역할을 합니다. 다만 실제 서비스에서는 로그인, 접근 권한, 개인정보 보호, 보관 기간을 반드시 추가해야 합니다.

---

## 6. pandas는 어디에 사용되었나?

### 사용 위치

`momcare_app/views.py`의 `summary()` 함수에서 사용됩니다.

```python
frame = pd.DataFrame(rows)
averages = frame.mean(numeric_only=True).round(1).to_dict()
```

### pandas의 역할

pandas는 표 형태의 데이터를 다루는 Python 라이브러리입니다. MomCare에서는 최근 체크인 목록을 표로 바꾼 뒤, 수면·식사·기분·통증·기운의 평균을 계산합니다.

예를 들어 최근 기록이 다음과 같다면 pandas는 각 열의 평균을 계산할 수 있습니다.

```text
sleep  meal  mood  pain  energy
4      4     3     2     4
3      4     4     1     3
4      3     3     2     4
```

그 결과를 웹 화면의 “회복 리듬” 숫자와 진행 막대에 사용합니다.

### 산모 케어에서의 의미

하루 기록만 보면 “오늘 힘들다”는 사실만 알 수 있습니다. 여러 기록의 평균을 보면 수면이 계속 부족한지, 기분이 나아지는지, 통증이 줄어드는지와 같은 흐름을 볼 수 있습니다. 여기서 중요한 점은 이 숫자가 의료 진단 점수가 아니라 **생활 기록을 보기 쉽게 정리한 참고 지표**라는 것입니다.

---

## 7. OpenAI는 어디에 사용되었나?

### 사용 위치

`momcare_app/views.py`의 `ai_consult()` 함수에서 OpenAI Python 라이브러리를 선택적으로 불러옵니다.

```python
from openai import OpenAI
client = OpenAI(api_key=api_key)
response = client.chat.completions.create(...)
```

### 동작 방식

1. 사용자가 AI 상담 화면에 질문을 입력합니다.
2. JavaScript가 `/api/ai-consult`로 질문을 보냅니다.
3. Python이 `OPENAI_API_KEY`가 있는지 확인합니다.
4. 키가 있으면 OpenAI에 안전한 상담 안내를 요청합니다.
5. 키가 없거나 연결에 실패하면 `_fallback_answer()`가 기본 안내를 제공합니다.
6. 답변과 함께 “의료진의 진단을 대신하지 않는다”는 문구를 표시합니다.

### 왜 기본 답변도 넣었나?

OpenAI 키가 없다고 웹사이트 전체 상담 기능이 멈추면 개발과 테스트가 어렵습니다. 그래서 수유, 수면, 응급 증상 등 자주 나올 수 있는 질문에는 기본 안내를 준비했습니다. 이 구조를 **안전한 대체 경로 또는 fallback**이라고 합니다.

### 산모 케어에서의 의미

산모는 짧은 질문을 빠르게 남기고, 다음에 무엇을 확인해야 하는지 안내받을 수 있습니다. 하지만 AI는 진단을 내리거나 약을 처방하는 의료인이 아닙니다. 따라서 현재 코드는 응급 상황이면 119나 의료기관을 먼저 안내하고, 일반적인 질문도 참고용으로만 답하도록 제한했습니다.

### 실제 서비스 전 주의점

- API 키는 JavaScript에 직접 넣지 않고 서버 환경변수에 보관해야 합니다.
- 질문과 답변에 개인정보가 포함되지 않도록 안내해야 합니다.
- 의료진 검수와 답변 품질 검사가 필요합니다.
- 응급 증상 분류는 별도 안전 정책과 사람 상담 연결이 필요합니다.

---

## 8. JavaScript는 어디에 사용되었나?

### 사용 위치

`momcare/static/js/app.js`

JavaScript는 웹 브라우저 안에서 실행됩니다. 페이지를 새로고침하지 않고 화면을 바꾸거나 서버와 통신할 때 사용합니다.

### 주요 기능

#### 메뉴 이동

```javascript
showView('checkin')
```

홈, AI 상담, 상태 체크, 마음 자가체크, 정보, 기관, 커뮤니티 화면을 하나의 HTML 안에서 전환합니다.

#### 상태 체크 버튼

사용자가 1부터 5 중 하나를 누르면 `state.checkin`에 값이 저장됩니다. 제출 버튼을 누르면 `fetch()`가 JSON 형태로 Django API를 호출합니다.

```javascript
fetch('/api/checkins', {
  method: 'POST',
  headers: {'Content-Type': 'application/json'},
  body: JSON.stringify(payload)
})
```

#### EPDS 진행 화면

10개 문항을 한 번에 하나씩 보여주고, 이전·다음 버튼과 진행률을 관리합니다. 마지막 문항을 선택하면 `/api/epds`로 결과를 보냅니다.

#### AI 질문 상담

질문을 서버로 보내고, 돌아온 답변을 결과 카드에 표시합니다. 사용자가 자주 묻는 질문을 바로 입력할 수 있는 추천 질문 버튼도 JavaScript로 연결되어 있습니다.

#### 기관 검색

지역이나 기관명을 입력하면 화면에 있는 기관 목록을 바로 필터링합니다. “야간·휴일”, “마음 상담” 버튼도 목록을 분류합니다.

#### 커뮤니티

게시글을 불러오고, 새 글을 작성하고, 공감 버튼을 눌렀을 때 API를 다시 호출합니다.

### 산모 케어에서의 의미

산모가 짧은 시간 안에 사용할 수 있도록 화면 반응을 빠르게 만들고, 입력한 결과를 즉시 보여줍니다. 특히 자가체크의 진행률, 상태 선택 색상, 저장 완료 알림은 사용자가 현재 무엇을 하고 있는지 놓치지 않게 돕습니다.

---

## 9. HTML과 CSS는 어디에 사용되었나?

### HTML: 화면의 뼈대

`momcare/templates/index.html`은 다음 화면을 구성합니다.

- 오늘의 홈 대시보드
- AI 질문상담
- 산모 상태 체크
- 산후우울 마음 자가체크
- 영양·운동 정보
- 상담 기관과 야간·휴일 진료 안내
- 마미 라운지 커뮤니티
- 설정 화면

HTML은 제목, 버튼, 입력창, 카드, 메뉴 같은 요소를 정의합니다. `data-view`, `data-question`, `data-filter` 같은 속성은 JavaScript가 버튼의 역할을 알아보는 데 사용합니다.

### CSS: 따뜻하고 읽기 쉬운 화면

`momcare/static/css/style.css`는 다음을 담당합니다.

- 크림색 배경과 코랄 포인트 색상
- 카드와 버튼의 둥근 모서리
- 왼쪽 고정 메뉴
- 자가체크 선택 상태
- 결과 알림 카드
- 모바일 화면에서 메뉴가 접히는 반응형 처리

산모 케어에서는 화면이 너무 복잡하거나 자극적이면 피로감을 줄 수 있습니다. 그래서 여백, 낮은 대비의 배경, 짧은 문장, 큰 버튼을 사용했습니다.

---

## 10. JSON과 API는 무엇인가?

JSON은 데이터를 주고받을 때 사용하는 간단한 형식입니다.

```json
{
  "sleep": 4,
  "meal": 4,
  "mood": 3,
  "pain": 2,
  "energy": 4
}
```

이 값은 JavaScript에서 Python 서버로 전송됩니다. Python은 저장 후 다음과 같은 JSON을 돌려줍니다.

```json
{
  "ok": true,
  "summary": "괜찮아요, 작은 휴식을 더해요",
  "wellness": 3.8
}
```

API는 화면과 서버 사이의 통신 창구입니다. 화면을 담당하는 JavaScript와 저장·계산을 담당하는 Python을 분리하면서도 서로 연결할 수 있게 합니다.

---

## 11. Docker와 Git의 의미

### Docker: 실행 환경 포장

`Dockerfile`은 Python 버전, 필요한 라이브러리 설치, Django 실행 명령을 한 곳에 적어둔 파일입니다. 다른 서버에서도 같은 순서로 프로그램을 준비할 수 있게 해줍니다.

현재 Dockerfile은 다음 작업을 합니다.

1. Python 3.12 기반 환경을 선택합니다.
2. `requirements.txt`의 Django·pandas·OpenAI를 설치합니다.
3. 프로젝트 파일을 복사합니다.
4. 데이터베이스 마이그레이션을 실행합니다.
5. 3000번 포트에서 Django를 실행합니다.

### Git: 코드 버전 관리

Git은 코드를 저장하고 변경 이력을 남기는 프로그램입니다. MomCare 프로젝트는 다음 체크포인트를 저장했습니다.

- `774b4a8`: 핵심 산모 케어 기능 구현
- `538d39d`: Docker 배포 파일 추가

코드를 잘못 수정했을 때 이전 버전으로 돌아갈 수 있고, 여러 사람이 작업할 때 변경 내용을 확인할 수 있습니다.

---

## 12. 파일별 역할 요약

```text
momcare/
├── manage.py                 Django 실행 명령
├── requirements.txt          설치할 Python 프로그램 목록
├── Dockerfile                컨테이너 실행 방법
├── app.config.ts             프로젝트 로고 설정
├── plan.md                   디자인·구현 계획
├── TODO.md                   기능 완료 목록
├── REFERENCES.md             참고 앱·건강 정보 출처
├── momcare.sqlite3           SQLite 데이터베이스
│
├── momcare/
│   ├── settings.py           Django 환경 설정
│   ├── urls.py               주소와 기능 연결
│   └── wsgi.py               서버 배포용 진입점
│
├── momcare_app/
│   ├── models.py             데이터베이스 테이블 설계
│   ├── views.py              요청 처리·pandas·OpenAI·API
│   └── migrations/           모델 변경을 데이터베이스에 반영하는 기록
│
└── momcare/
    ├── templates/index.html  웹 화면 HTML
    └── static/
        ├── css/style.css     디자인과 반응형 화면
        ├── js/app.js         브라우저 동작과 API 통신
        └── img/              MomCare 로고 SVG
```

---

## 13. 기능별로 어떤 기술이 함께 움직이나?

### 산모 상태 체크

`index.html`이 입력 화면을 만들고, `app.js`가 선택값을 모읍니다. `views.py`가 값을 확인한 뒤 `models.py`의 `CheckIn`에 저장합니다. 다시 `summary()`를 호출하면 pandas가 평균을 계산하고 JavaScript가 회복 리듬 카드에 표시합니다.

### 산후우울 마음 자가체크

`app.js`가 10개 문항을 순서대로 보여줍니다. 마지막에 Python의 `epds()`가 점수를 합산하고 결과 문구를 선택합니다. `EpdsResult` 모델은 결과를 저장합니다. 이 기능은 진단이 아니라 선별과 도움 연결을 위한 기능입니다.

### AI 육아 질문 상담

`app.js`가 질문을 받아 `ai_consult()`에 보냅니다. `views.py`는 OpenAI 키가 있으면 AI 답변을 요청하고, 없으면 기본 답변을 사용합니다. 모든 답변에는 의료진의 진단을 대신하지 않는다는 안내가 붙습니다.

### 커뮤니티

HTML이 게시판과 글쓰기 모달을 만들고, JavaScript가 글 작성 API를 호출합니다. Python은 `CommunityPost`와 `Comment`에 저장합니다. 공감 수는 게시글의 `likes` 값으로 관리합니다. 현재 댓글 저장 API는 준비되어 있고, 화면의 댓글 버튼은 다음 업데이트에서 입력 UI를 연결할 수 있도록 남겨둔 상태입니다.

---

## 14. 초급 학습 순서

처음부터 모든 파일을 한 번에 공부하기보다 다음 순서가 좋습니다.

1. `index.html`을 열어 화면에 어떤 요소가 있는지 확인합니다.
2. `style.css`에서 색상·크기·모바일 반응형 규칙을 확인합니다.
3. `app.js`에서 버튼 클릭과 `fetch()` 요청을 읽습니다.
4. `urls.py`에서 `/api/checkins` 같은 주소가 어디로 연결되는지 확인합니다.
5. `views.py`에서 요청을 받고 결과를 만드는 과정을 읽습니다.
6. `models.py`에서 저장할 데이터의 모양을 읽습니다.
7. `summary()`의 pandas 계산을 직접 숫자로 바꿔보며 실험합니다.
8. 마지막으로 `ai_consult()`의 OpenAI 연결과 fallback 구조를 살펴봅니다.

추천 실습은 “상태 체크에 새로운 항목 하나 추가하기”입니다. 화면 HTML에 항목을 추가하고, JavaScript payload에 값을 넣고, 모델에 필드를 추가한 뒤, migration을 실행하면 전체 연결 구조를 연습할 수 있습니다.

---

## 15. 실제 서비스로 발전시키기 전에 필요한 것

현재 프로젝트는 기능을 이해하고 시연하기 위한 웹사이트입니다. 실제 산모용 서비스로 운영하려면 다음을 추가로 검토해야 합니다.

- 회원가입·로그인과 사용자별 데이터 분리
- 개인정보 암호화와 접근 권한
- 개인정보처리방침·이용약관·기록 보관 기간
- 의료진의 콘텐츠와 자가체크 문항 검수
- 기관 정보의 공식 API 연동과 정기 업데이트
- OpenAI 질문에 개인정보가 입력되지 않도록 필터링
- 응급 상황의 사람 상담 연결과 운영 체계
- `@csrf_exempt` API를 실제 인증 방식에 맞게 변경
- SQLite에서 관리형 데이터베이스로 전환
- 커뮤니티 신고·차단·관리자 검토 기능

가장 중요한 의미는 기술을 많이 넣는 것이 아니라, 산모가 불안한 순간에 **안전한 정보와 다음 행동을 빠르게 찾게 하는 것**입니다. pandas의 숫자, OpenAI의 문장, Django의 저장 기능은 모두 그 목적을 돕는 도구입니다.
