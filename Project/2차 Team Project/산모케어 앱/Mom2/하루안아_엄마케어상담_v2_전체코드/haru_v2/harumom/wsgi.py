# haru/harumom/wsgi.py : 기본 wsgi 파일
import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'harumom.settings')
application = get_wsgi_application()
