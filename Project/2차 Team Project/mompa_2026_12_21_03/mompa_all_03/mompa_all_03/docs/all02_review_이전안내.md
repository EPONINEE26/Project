# all_02_review — 검토용 통합본
기존 all_01 기반. 확정된 누락 및 오류만 수리했으며 홈 화면 배치와 가족 권한은 협의 전 보류. 개인 테스트 DB 미이관. 가상 OCR 실험 자료는 개발본에 포함(배포본에서는 제거 검토). 앨범·알레르기 실제 DB 기능은 추가 구현 필요.
상세 내용: docs/mompa_공통연동_팀원별확인가이드_2026-12-28.md

## 실행
- 원본과 별도 폴더에 풉니다.
- Python 가상환경을 준비하고 python -m pip install -r requirements.txt
- .env.example을 개인 .env로 복사하고 필요한 값만 설정합니다.
- 이 압축에는 데이터베이스가 없습니다. 새 DB로 실행할 경우 python manage.py migrate (건강 일정 기준 61건 자동 적재).
- 기존 all_01 DB를 유지해야 한다면 원래 DB를 백업하고 이 새 폴더에 DB 사본을 넣은 뒤 migrate 합니다. 개인팀 DB와 섞거나 원본을 덮어쓰지 않습니다.
- python manage.py check, python manage.py runserver
- 메일/OCR/AI 실제 서비스는 필요한 별도 의존성 및 환경변수 설정 후 담당자가 추가 검증합니다.
