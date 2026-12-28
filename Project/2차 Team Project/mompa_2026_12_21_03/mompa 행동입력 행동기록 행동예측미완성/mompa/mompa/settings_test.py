from .settings import *

# 테스트 전용 DB
DATABASES['default']['NAME'] = BASE_DIR / 'db_test.sqlite3'