# haru/manage.py : 장고 명령 실행 파일 (runserver, makemigrations, migrate)
import os
import sys


def main():
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'harumom.settings')
    from django.core.management import execute_from_command_line
    execute_from_command_line(sys.argv)


if __name__ == '__main__':
    main()
