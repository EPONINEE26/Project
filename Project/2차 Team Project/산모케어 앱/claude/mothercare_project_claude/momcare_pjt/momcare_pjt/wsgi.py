# momcare_pjt/momcare_pjt/wsgi.py : 기본 wsgi 파일
import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'momcare_pjt.settings')
application = get_wsgi_application()
