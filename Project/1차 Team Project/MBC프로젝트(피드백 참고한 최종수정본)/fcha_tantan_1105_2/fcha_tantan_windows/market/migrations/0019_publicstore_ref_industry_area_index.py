# 2026-11-05 지역상권분석 첫 로딩 속도 개선: 서울 업종 비중 집계용 커버링 인덱스

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('market', '0018_remove_inquiry_share_phone'),
    ]

    operations = [
        migrations.AddIndex(
            model_name='publicstore',
            index=models.Index(fields=['reference_on', 'industry', 'area'], name='public_store_ref_ind_area'),
        ),
    ]
