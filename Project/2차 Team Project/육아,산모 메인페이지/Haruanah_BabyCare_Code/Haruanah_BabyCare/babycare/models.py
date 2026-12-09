from django.conf import settings
from django.db import models


class Baby(models.Model):
    member = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    display_name = models.CharField('표시명', max_length=40)
    birth_date = models.DateField('생년월일')


class CareRecord(models.Model):
    KINDS = [('FEED', '수유'), ('SLEEP', '수면'), ('DIAPER', '배변')]
    baby = models.ForeignKey(Baby, on_delete=models.CASCADE)
    record_date = models.DateField('날짜')
    record_time = models.TimeField('시각')
    kind = models.CharField('유형', max_length=10, choices=KINDS)
    feed_ml = models.PositiveSmallIntegerField('수유량(mL)', blank=True, null=True)
    sleep_min = models.PositiveSmallIntegerField('수면 시간(분)', blank=True, null=True)
    diaper_note = models.CharField('배변 메모', max_length=80, blank=True)
    temperature = models.DecimalField('체온(°C)', max_digits=4, decimal_places=1, blank=True, null=True)
    condition_note = models.CharField('컨디션 메모', max_length=200, blank=True)

    class Meta:
        ordering = ['-record_date', '-record_time', '-id']


class CommunityPost(models.Model):
    member = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    title = models.CharField('제목', max_length=100)
    body = models.TextField('내용', max_length=2000)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at', '-id']
