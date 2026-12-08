SWEET MAP 개발 시연판
Windows VS Code 터미널에서 manage.py가 있는 폴더를 열고:
python -m pip install -r requirements.txt
python manage.py runserver
브라우저: http://127.0.0.1:8000/

12종 과일 SVG 일러스트, 가상 산지별 당도/가격 JSON, Django JSON API, 순위, 가성비 계산, 구매 시나리오, 사진 미리보기, 날짜 계산, 목표 당도 조건 확인 포함.
실제 AI-Hub 데이터 및 API 키 미제공으로 학습, 실제 예측, 카카오 지도, OpenAI 리포트, 네이버 상품 API, SMTP, DB 저장, 자동 스케줄러 미구현. 제공된 데이터셋 번호 및 API 사양 미검증. 사진만으로 정확한 당도 측정은 보장 불가. 산지와 수치는 시연용이며 실제 출하 정보 아님. 네이버 링크는 일반 검색이며 제휴 링크 아님.
프런트엔드는 외부 CDN 없이 동작하도록 기본 JavaScript fetch를 사용함(jQuery 미사용).

V2 회원 및 커뮤니티 추가
실행 순서: python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
회원가입 후 게시글 및 댓글 작성 가능. 비회원 열람 가능.
기존 과일 기능은 시연 상태 유지. Django 기본 인증 및 일반 POST 폼 사용.

[V3] START.bat 실행 또는 python manage.py runserver 실행. 서버 시작 전에 migrate 자동 적용. 기존 DB는 삭제하지 않음. 기존 DB의 마이그레이션 기록과 실제 테이블이 불일치하는 경우 별도 복구 필요.
