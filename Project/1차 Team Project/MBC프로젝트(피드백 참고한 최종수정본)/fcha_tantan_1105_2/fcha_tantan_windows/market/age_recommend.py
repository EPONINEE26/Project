"""지역상권분석 '연령대 기반 추천 업종' (2026-11-05)

선택 상권의 상주인구·직장인구 연령 분포(PopulationStat.by_age, 실데이터)와
업종별 연령 친화도를 곱해 업종 순위를 냅니다.

- 친화도 기본값(AFFINITY)은 프차 탄탄이 정한 '참고용 규칙'이며 통계가 아닙니다.
- 같은 상권의 업종별 연령 매출(IndustrySales.by_age)이 적재되면 그 업종은 실제 매출 비중으로 자동 대체합니다.
- 연령 분포가 일부 누락된 인구 자료는 비율을 만들지 않고 계산에서 뺍니다(허위 수치 방지).
"""
from django.db.models import Count
from .analysis_models import PopulationStat, IndustrySales

BANDS = ['10대', '20대', '30대', '40대', '50대', '60대+']
ALIASES = {'60대': '60대+', '60대 이상': '60대+', '60세 이상': '60대+', '70대 이상': '60대+', '70대': '60대+'}
TOP = 5

# 업종(브랜드 category 값 그대로) → 연령대별 친화도 0~1 [10대, 20대, 30대, 40대, 50대, 60대+]
# resident: 거주민의 생활·가족 소비 / worker: 출근 시간대의 점심·커피·퇴근 후 소비
AFFINITY = {
    '카페':              {'resident': [.5, .9, .8, .5, .4, .3], 'worker': [.3, .9, 1, .8, .6, .3]},
    '한식':              {'resident': [.1, .3, .5, .7, .9, 1],  'worker': [.1, .5, .8, 1, 1, .8]},
    '분식':              {'resident': [1, .7, .4, .4, .3, .2],  'worker': [.3, .8, .6, .5, .4, .2]},
    '패스트푸드':        {'resident': [1, .9, .5, .4, .2, .1],  'worker': [.4, .9, .6, .4, .3, .1]},
    '치킨':              {'resident': [.6, .8, .9, .8, .5, .3], 'worker': [.2, .7, .8, .7, .5, .2]},
    '피자':              {'resident': [.8, .6, .8, .8, .4, .2], 'worker': [.1, .3, .3, .3, .2, .1]},
    '주점':              {'resident': [0, .6, .5, .4, .4, .3],  'worker': [0, .8, 1, .9, .8, .4]},
    '일식':              {'resident': [.2, .6, .7, .6, .5, .4], 'worker': [.1, .7, .9, .8, .7, .4]},
    '중식':              {'resident': [.3, .4, .6, .7, .7, .7], 'worker': [.2, .5, .7, .8, .8, .6]},
    '제과제빵':          {'resident': [.5, .6, .8, .8, .6, .5], 'worker': [.2, .6, .7, .6, .5, .3]},
    '음료 (커피 외)':    {'resident': [.9, .9, .5, .3, .2, .1], 'worker': [.4, .8, .6, .4, .3, .1]},
    '편의점':            {'resident': [.8, .9, .6, .5, .5, .5], 'worker': [.4, .9, .8, .7, .6, .4]},
    '미용실':            {'resident': [.4, .8, .7, .7, .7, .6], 'worker': [.2, .6, .6, .5, .4, .2]},
    '세탁':              {'resident': [.1, .6, .7, .7, .6, .5], 'worker': [0, .3, .3, .3, .2, .1]},
    '교육 (교과)':       {'resident': [1, .1, .4, .9, .4, .1], 'worker': [0, 0, 0, 0, 0, 0]},
    '교육 (외국어)':     {'resident': [.9, .5, .5, .7, .3, .1], 'worker': [0, .4, .4, .2, .1, 0]},
    '유아 관련 (교육 외)': {'resident': [0, .2, 1, .6, .1, .1], 'worker': [0, 0, 0, 0, 0, 0]},
    '스포츠 관련':       {'resident': [.5, .8, .8, .6, .4, .2], 'worker': [.1, .7, .8, .6, .4, .1]},
    '반려동물 관련':     {'resident': [0, .6, .8, .6, .5, .4], 'worker': [0, 0, 0, 0, 0, 0]},
    '약국':              {'resident': [.2, .2, .4, .5, .8, 1],  'worker': [.1, .2, .3, .4, .5, .6]},
    '안경':              {'resident': [.4, .3, .3, .5, .7, .7], 'worker': [.1, .3, .4, .5, .6, .4]},
    'PC방':              {'resident': [1, .8, .2, .1, 0, 0],    'worker': [0, .3, .1, 0, 0, 0]},
}
GROUP_LABEL = {'resident': '상주인구', 'worker': '직장인구'}


def age_shares(by_age):
    """by_age → {연령대: 비율(0~1)}. 숫자가 아닌 값이 하나라도 있으면 None(비율을 만들지 않음)."""
    if not isinstance(by_age, dict) or not by_age:
        return None
    merged = {}
    for key, value in by_age.items():
        if not isinstance(value, (int, float)) or isinstance(value, bool) or value < 0:
            return None
        band = ALIASES.get(str(key).strip(), str(key).strip())
        if band not in BANDS:
            return None
        merged[band] = merged.get(band, 0) + value
    total = sum(merged.values())
    return {band: merged.get(band, 0) / total for band in BANDS} if total else None


def sales_affinity(area):
    """같은 상권의 최신 기간 업종별 연령 매출 → {업종: [연령대별 친화도]} (가장 큰 연령대 = 1)."""
    rows = IndustrySales.objects.filter(area=area).exclude(by_age={}).select_related('industry')
    latest = rows.order_by('-period').values_list('period', flat=True).first()
    if latest is None:
        return {}, None
    totals = {}
    for row in rows.filter(period=latest):
        category = row.industry.brand_category
        shares = age_shares(row.by_age)
        if not category or shares is None:
            continue
        acc = totals.setdefault(category, [0.0] * len(BANDS))
        for i, band in enumerate(BANDS):
            acc[i] += shares[band]
    result = {}
    for category, values in totals.items():
        peak = max(values)
        if peak:
            result[category] = [round(v / peak, 3) for v in values]
    return result, latest


def age_recommendations(area, brands=None):
    if not area:
        return {'available': False, 'note': '위치를 저장해 상권이 선택되면 상주·직장인구 연령대로 계산합니다.'}
    groups = []
    for kind in ['resident', 'worker']:
        stat = PopulationStat.objects.filter(area=area, kind=kind).select_related('source').order_by('-period').first()
        shares = age_shares(stat.by_age) if stat else None
        if shares and stat.total:
            groups.append({'kind': kind, 'label': GROUP_LABEL[kind], 'stat': stat, 'shares': shares,
                           'bars': [{'label': b, 'width': round(shares[b] * 100, 1)} for b in BANDS]})
    if not groups:
        return {'available': False, 'note': '이 상권의 상주·직장인구 연령 자료가 없거나 일부 연령이 누락되어 계산하지 않습니다.'}
    population = sum(g['stat'].total for g in groups)
    for g in groups:
        g['weight'] = g['stat'].total / population
        g['weight_pct'] = round(g['weight'] * 100, 1)
    actual, sales_period = sales_affinity(area)
    brand_counts = {}
    if brands is not None:
        # order_by()로 기존 정렬을 지워야 정렬 필드가 GROUP BY에 끼어 브랜드마다 1개로 세는 일을 막습니다.
        brand_counts = dict(brands.order_by().values_list('category').annotate(n=Count('id')))
    rows = []
    for category, rule in AFFINITY.items():
        score, best = 0.0, None
        for g in groups:
            curve = actual.get(category) or rule[g['kind']]
            for i, band in enumerate(BANDS):
                part = g['weight'] * g['shares'][band] * curve[i]
                score += part
                if best is None or part > best[0]:
                    best = (part, g['label'], band, round(g['shares'][band] * 100, 1))
        if score <= 0:
            continue
        rows.append({'category': category, 'score': round(score * 100), 'basis': '실제 매출' if category in actual else '참고 규칙',
                     'driver': f"{best[1]} {best[2]} {best[3]}%", 'brands': brand_counts.get(category, 0)})
    rows.sort(key=lambda r: (-r['score'], r['category']))
    return {'available': True, 'groups': groups, 'rows': rows[:TOP], 'sales_period': sales_period,
            'uses_sales': any(r['basis'] == '실제 매출' for r in rows[:TOP]),
            'period': groups[0]['stat'].period, 'sources': sorted({g['stat'].source.name for g in groups if g['stat'].source_id})}
