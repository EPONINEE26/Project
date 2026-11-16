from django.test import TestCase
from .analysis_models import CommercialArea, DataSource, IndustryCode, IndustrySales, PopulationStat
from .age_recommend import age_recommendations, age_shares


class AgeRecommendTests(TestCase):
    def setUp(self):
        self.source = DataSource.objects.create(name='서울시 상권분석서비스', collected_on='2026-11-03')
        self.area = CommercialArea.objects.create(code='a', version='v', name='a', area_type='t', admin_code='1', source=self.source)

    def pop(self, kind, total, by_age):
        PopulationStat.objects.create(area=self.area, source=self.source, period='2026Q2', unit='명', kind=kind, total=total, by_age=by_age)

    def test_no_area_or_no_population(self):
        self.assertFalse(age_recommendations(None)['available'])
        self.assertFalse(age_recommendations(self.area)['available'])

    def test_incomplete_age_data_is_not_turned_into_shares(self):
        self.assertIsNone(age_shares({'20대': 10, '30대': None}))
        self.assertIsNone(age_shares({'20대': 10, '알수없음': 3}))
        self.assertEqual(age_shares({'60대': 1, '60대 이상': 1, '20대': 2})['60대+'], 0.5)

    def test_worker_heavy_area_ranks_worker_industries(self):
        self.pop('resident', 10, {'10대': 1, '20대': 1, '30대': 2, '40대': 2, '50대': 2, '60대 이상': 2})
        self.pop('worker', 990, {'10대': 0, '20대': 300, '30대': 400, '40대': 200, '50대': 80, '60대 이상': 10})
        rec = age_recommendations(self.area)
        self.assertTrue(rec['available'])
        self.assertEqual([g['weight_pct'] for g in rec['groups']], [1.0, 99.0])
        top = [r['category'] for r in rec['rows']]
        self.assertIn('카페', top[:3])
        self.assertNotIn('교육 (교과)', top)  # 직장인구에게 교과 교육 친화도 0
        self.assertTrue(all(r['basis'] == '참고 규칙' for r in rec['rows']))

    def test_brand_count_ignores_queryset_ordering(self):
        from brands.models import Brand
        for i in range(3):
            Brand.objects.create(slug=f'cafe{i}', name=f'카페{i}', category='카페')
        self.pop('worker', 100, {'10대': 0, '20대': 50, '30대': 50, '40대': 0, '50대': 0, '60대 이상': 0})
        rows = {r['category']: r for r in age_recommendations(self.area, Brand.objects.order_by('name'))['rows']}
        self.assertEqual(rows['카페']['brands'], 3)

    def test_family_resident_area_ranks_education(self):
        self.pop('resident', 1000, {'10대': 350, '20대': 30, '30대': 100, '40대': 400, '50대': 80, '60대 이상': 40})
        top = [r['category'] for r in age_recommendations(self.area)['rows']]
        self.assertEqual(top[0], '교육 (교과)')

    def test_real_sales_replace_rule_curve(self):
        self.pop('worker', 1000, {'10대': 0, '20대': 0, '30대': 0, '40대': 0, '50대': 0, '60대 이상': 1000})
        pizza = IndustryCode.objects.create(system='t', code='CS1', name='피자', brand_category='피자')
        IndustrySales.objects.create(area=self.area, source=self.source, period='2026Q2', unit='원', industry=pizza,
                                     by_age={'10대': 0, '20대': 0, '30대': 0, '40대': 0, '50대': 0, '60대 이상': 100})
        rec = age_recommendations(self.area)
        self.assertEqual(rec['rows'][0]['category'], '피자')
        self.assertEqual(rec['rows'][0]['basis'], '실제 매출')
        self.assertEqual(rec['sales_period'], '2026Q2')
