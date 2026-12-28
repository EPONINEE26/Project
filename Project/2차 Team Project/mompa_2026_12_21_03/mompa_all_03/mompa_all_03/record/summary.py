"""선택한 아이의 생활기록 통계. 학습된 AI 모델의 결과가 아님."""
from datetime import timedelta
from statistics import median
from django.utils import timezone
from .models import SleepRecord, FeedingRecord, DiaperRecord


def _estimate(records, attr, detail, now):
    if not records:
        return {'time': '기록 부족', 'remaining': '완료 기록 3건 이상 필요', 'last': '기록 없음', 'detail': ''}
    dates = sorted({getattr(r, attr) for r in records})
    last = records[0]
    data = {'last': timezone.localtime(dates[-1]).strftime('%m.%d %H:%M'), 'detail': detail(last),
            'time': '기록 부족', 'remaining': '완료 기록 3건 이상 필요'}
    if len(dates) >= 3:
        interval = median([b - a for a, b in zip(dates, dates[1:])])
        predicted = dates[-1] + interval
        if predicted <= now:
            data.update(time='예상 시각 지남', remaining='새 기록을 입력해 주세요')
        else:
            data.update(time=timezone.localtime(predicted).strftime('%m.%d %H:%M'),
                        remaining='과거 기록 간격의 중앙값 기준')
    return data


def predictions(child):
    if not child:
        return {}
    now = timezone.now()
    earliest = now - timedelta(days=14)
    sleep = list(SleepRecord.objects.filter(child=child, start_at__gte=earliest, end_at__lte=now, end_at__gt=models_start()).order_by('-start_at')[:30])
    feed = list(FeedingRecord.objects.filter(child=child, status='completed', start_at__range=(earliest, now)).order_by('-start_at')[:30])
    diaper = list(DiaperRecord.objects.filter(child=child, record_at__range=(earliest, now)).order_by('-record_at')[:30])
    return {
        'sleep': _estimate(sleep, 'start_at', lambda r: f'{int((r.end_at-r.start_at).total_seconds()//60)}분 수면', now),
        'feed': _estimate(feed, 'start_at', lambda r: f'{r.amount_ml} ml' if r.amount_ml is not None else '수유량 미입력', now),
        'diaper': _estimate(diaper, 'record_at', lambda r: r.get_diaper_type_display(), now),
    }


def models_start():
    from django.db.models import F
    return F('start_at')


def today_summary(child):
    if not child:
        return None
    now = timezone.now()
    start = timezone.localtime(now).replace(hour=0, minute=0, second=0, microsecond=0)
    sleep = list(SleepRecord.objects.filter(child=child, start_at__lte=now, end_at__gt=start, end_at__lte=now).filter(end_at__gt=models_start()))
    minutes = int(sum((r.end_at-max(start, r.start_at)).total_seconds() for r in sleep)//60)
    feed = list(FeedingRecord.objects.filter(child=child, status='completed', start_at__range=(start, now)))
    amounts = [r.amount_ml for r in feed if r.amount_ml is not None]
    diapers = list(DiaperRecord.objects.filter(child=child, record_at__range=(start, now)))
    return {'sleep_count': len(sleep), 'sleep_time': f'{minutes//60}시간 {minutes%60}분',
            'feed_count': len(feed), 'feed_ml': sum(amounts) if amounts else '—',
            'feed_avg': round(sum(amounts)/len(amounts),1) if amounts else '—',
            'diaper_count': len(diapers), 'urine': sum(r.diaper_type in ('urine','both') for r in diapers),
            'stool': sum(r.diaper_type in ('stool','both') for r in diapers)}
