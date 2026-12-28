"""윤건희 팀원의 기존 제공 fixture를 기준 사전으로 적재 (개인 기록 아님)."""
import json
from pathlib import Path
from django.db import migrations


def seed(apps, schema_editor):
    items = json.loads((Path(__file__).resolve().parent.parent / 'fixtures' / 'allergy_seed.json').read_text(encoding='utf-8'))
    for row in items:
        model = apps.get_model(*row['model'].split('.'))
        fields = dict(row['fields'])
        key = 'name_ko' if row['model'].endswith('allergen') else 'code'
        name = fields.pop(key)
        model.objects.using(schema_editor.connection.alias).get_or_create(**{key: name}, defaults=fields)


class Migration(migrations.Migration):
    dependencies = [('allergy', '0001_initial')]
    operations = [migrations.RunPython(seed, migrations.RunPython.noop)]
