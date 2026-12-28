"""알레르기 화면의 컨텍스트를 기존 모델에서 조회한다."""
from django.db import transaction
from django.utils import timezone
from django.urls import reverse
from .models import AllergyTest, AllergyResult, ExcludedFood, Reaction, Allergen, Symptom


def tests(child):
    cards = []
    for test in AllergyTest.objects.filter(child=child, status='done', deleted_at=None).prefetch_related('results'):
        items = [{'name': r.item_name, 'value': f'{r.value_mark}{r.value}' if r.value is not None else '',
                  'klass': r.klass} for r in test.results.all()]
        cards.append({'id': test.public_id, 'day': test.test_date, 'kind': test.kind,
                      'source': test.get_source_display(), 'items': items,
                      'positive': sum(r['klass'] is not None and r['klass'] >= 2 for r in items)})
    return cards


def excluded(child):
    return [{'id': str(f.public_id), 'name': f.name, 'reason': f.reason, 'detail': f.detail,
             'memo': f.memo, 'source': '검사 기록' if f.source_test_id else '반응 기록' if f.source_reaction_id else '직접 입력',
             'start': f.start_date, 'end': f.end_date}
            for f in ExcludedFood.objects.filter(child=child)]


@transaction.atomic
def save_excluded(child, items):
    # 해당 아이의 목록만 갱신, 다른 아이·기존 근거 연결 보존
    qs = ExcludedFood.objects.filter(child=child)
    ids = [f['id'] for f in items]
    qs.exclude(public_id__in=ids).delete()
    for f in items:
        row = qs.filter(public_id=f['id']).first()
        values = dict(name=f['name'], reason=f['reason'], detail=f['detail'], memo=f['memo'],
                      start_date=f['start'], end_date=f['end'])
        if row:
            for key, value in values.items():
                setattr(row, key, value)
            row.save(update_fields=list(values))
        else:
            qs.create(child=child, public_id=f['id'], created_by=child.member, **values)


@transaction.atomic
def save_result(child, public_id, result, items, fields):
    # 부모가 확인한 결과만 저장. 원본 및 OCR 이미지 미보관.
    test, created = AllergyTest.objects.get_or_create(
        public_id=public_id, child=child, defaults={'created_by': child.member,
        'test_date': result['day'], 'kind': result['kind'],
        'source': result.get('source', 'manual'), 'status': 'done'})
    if not created:
        return test
    AllergyResult.objects.bulk_create([
        AllergyResult(test=test, allergen=Allergen.objects.filter(name_ko=i['name']).first(), **fields(i))
        for i in items])
    return test


def reactions(child, since, emergency_names, after_text):
    qs = Reaction.objects.filter(child=child, deleted_at=None).prefetch_related('symptoms')
    if since:
        qs = qs.filter(occurred_at__date__gte=since)
    rows = []
    for r in qs:
        symptoms = list(r.symptoms.all())
        rows.append({'occurred': timezone.localtime(r.occurred_at), 'food': r.food_name,
                     'allergen': r.allergen.name_ko if r.allergen else r.food_name,
                     'memo': r.memo, 'symptoms': [s.label for s in symptoms],
                     'emergency': bool(emergency_names([s.code for s in symptoms])),
                     'after': after_text(r.ate_at, r.occurred_at), 'has_photo': bool(r.photo),
                     'photo': '', 'photo_url': reverse('allergy:reaction_image', args=[r.public_id]) if r.photo else '', 'is_new': r.is_new_food, 'by': r.created_by.nickname if r.created_by else ''})
    return rows
