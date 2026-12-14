하루안아 커뮤니티 · COM-01~COM-06 오른쪽 메뉴 통일
manage.py가 있는 프로젝트에서 ZIP 내 community/와 static/을 기존 폴더에 합쳐 같은 경로의 파일을 교체합니다.
right_panel.html은 이번에 추가되는 공통 템플릿입니다.
홈·분류·검색은 community.html, 글쓰기는 write.html, 글 상세와 댓글은 post.html에서 공통 영역을 사용합니다.
로그인 상태에서는 로그인 버튼이 숨겨지고 아기케어·상담 메뉴는 남습니다. 화면에 들어오는 기존 로그인 제한은 그대로입니다.
views.py와 DB는 이 ZIP의 대상이 아닙니다. 저장 후 브라우저에서 Ctrl+F5로 새로고침합니다.
