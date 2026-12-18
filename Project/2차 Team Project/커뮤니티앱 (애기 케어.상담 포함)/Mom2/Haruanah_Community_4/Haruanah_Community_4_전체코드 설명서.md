# 하루안아 전체 코드 설명서 (Haruanah_Community_5, 2026-12-18)

## 1. 실행 방법
1. 압축을 새 폴더에 풉니다.
2. `START_SERVER.bat`을 더블클릭합니다. Django가 없으면 `python -m pip install -r requirements.txt`를 먼저 실행합니다.
3. 브라우저에서 http://127.0.0.1:8000/ 을 열고 회원가입합니다.

포함된 `db.sqlite3`는 테이블만 만든 빈 DB입니다. 예전 계정과 글은 없습니다.

## 2. 파일별 역할
| 파일 | 역할 |
|---|---|
| manage.py | Django 명령 실행 |
| babyproject/settings.py | 앱 등록, DB, static, 로그인 주소 |
| babyproject/urls.py | admin, accounts, 홈, community 주소 |
| babyproject/asgi.py, wsgi.py | 배포용 진입점 |
| home/views.py, urls.py | 홈 화면, 최근 글 2건 |
| home/templates/home/base.html | 공통 헤더, 2열 배치, 푸터, 색상 |
| home/templates/home/right_panel.html | 아이 프로필, 육아 요약 |
| home/templates/home/index.html | 홈 본문 |
| member/views.py, urls.py, apps.py | 회원가입, 로그인, 로그아웃 |
| member/templates/member/ | 로그인, 회원가입 화면 |
| community/models.py, migrations/ | 게시글, 댓글, 관찰 메모 테이블 |
| community/views.py, urls.py | 커뮤니티 기능과 주소 |
| community/admin.py | 관리자 화면 등록 |
| community/faq_content.py | FAQ 데이터 |
| community/parenting_knowledge_db.json | AI 상담 안내 자료 |
| community/templates/community/ | 게시판, 글쓰기, 상세, 케어 메뉴 |
| community/templates/care/ | 육아 일기, 발달 체크, 상담 기관, 소아 진료, AI 상담 |
| static/ | CSS, 이미지 |

## 3. 데이터 모델
| 모델 | 필드 | 의미 |
|---|---|---|
| CommunityPost | author, category, title, body, created_at | 게시글 |
| CommunityComment | post, author, body, created_at | 댓글. 댓글이 있으면 글 삭제 불가(PROTECT) |
| BabyObservation | author, body, created_at | 본인만 보는 메모 |

## 4. community/views.py 함수
| 함수 | 기능 |
|---|---|
| community, community_home | 목록, 분류, 검색, 내 글 |
| community_write | 글 저장 (제목 100자, 본문 5000자) |
| community_post | 상세, 댓글 저장 (300자) |
| community_post_delete, community_comment_delete | 권한 확인 후 삭제 |
| check_community_policy | 금지어, 전화번호, 주민등록번호 차단 |
| care_status, care_status_delete | 관찰 메모 저장, 삭제 |
| care_development | 월령·영역 선택 결과 표시 |
| care_support, care_clinics, care_faq | 안내 화면 |
| ai_counsel_chat | 질문 키워드를 JSON 자료와 비교해 답변 |

## 5. 확인 필요
- AI 상담은 OpenAI를 호출하지 않습니다.
- 아이 정보, 육아 요약, 일정은 담당 앱이 없어 빈 상태입니다.
- 기록, 앨범, 스토어, 약관 링크는 임시 `#`입니다.
- SUIT 글꼴 주소와 외부 링크의 접속 여부
- 금지어 검사는 띄어쓰기를 지워 비교하므로 정상 단어가 차단될 수 있습니다.
