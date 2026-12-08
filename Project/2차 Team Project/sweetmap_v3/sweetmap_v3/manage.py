import os, sys
from django.core.management import execute_from_command_line
os.environ.setdefault('DJANGO_SETTINGS_MODULE','sweetmap.settings')

# 서버 실행 전 데이터베이스 마이그레이션 자동 적용
if len(sys.argv) > 1 and sys.argv[1] == 'runserver':
    execute_from_command_line([sys.argv[0], 'migrate', '--noinput'])

execute_from_command_line(sys.argv)
