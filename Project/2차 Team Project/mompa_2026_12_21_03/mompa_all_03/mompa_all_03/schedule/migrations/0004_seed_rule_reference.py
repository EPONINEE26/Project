"""빈 DB에 기존 확정 건강 일정 기준을 적재합니다. 기존 값은 덮어쓰지 않습니다."""
from importlib import import_module
from django.db import migrations


def seed_rules(apps, schema_editor):
    Rule = apps.get_model('schedule', 'ScheduleRule')
    rules = Rule.objects.using(schema_editor.connection.alias)
    if rules.exists():
        # 기존 데이터는 보존합니다. 일부 데이터만 존재하면 임의로 복원하지 않습니다.
        if set(rules.values_list('rule_id', flat=True)) != set(range(1, 62)):
            raise ValueError('기존 일정 기준이 1~61번과 일치하지 않습니다. DB 백업 및 담당자 확인 후 진행하세요.')
        return
    source = import_module('schedule.migrations.0002_rule_v14')
    rows = source.read_rules()
    # self FK의 순서에 관계없이 전체 행을 한 번에 삽입합니다.
    rules.bulk_create([Rule(**row) for row in rows])
    if list(rules.order_by('rule_id').values(*source.COLUMNS)) != rows:
        raise ValueError('일정 기준 적재 결과가 원본 CSV와 다릅니다.')


class Migration(migrations.Migration):
    dependencies = [('schedule', '0003_align_selection_group')]
    operations = [migrations.RunPython(seed_rules, migrations.RunPython.noop)]
