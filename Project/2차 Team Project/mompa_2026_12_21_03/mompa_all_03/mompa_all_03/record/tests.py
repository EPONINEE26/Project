from datetime import timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from child.models import Child
from member.models import Member
from .models import SleepRecord


class ActiveMemberRecordTests(TestCase):
    def setUp(self):
        self.member = Member.objects.create(email='record@example.test', nickname='record', signup_type='mother')
        birth = timezone.localdate()-timedelta(days=100)
        self.first = Child.objects.create(member=self.member, name='첫째', birth_date=birth, gender='unknown')
        self.second = Child.objects.create(member=self.member, name='둘째', birth_date=birth, gender='unknown')
        session = self.client.session
        session['session_id'] = str(self.member.pk)
        session.save()
        self.client.get(reverse('record:dashboard'), {'child_id': self.second.pk})
        date = (timezone.localdate()-timedelta(days=1)).isoformat()
        self.data = {'start_date': date, 'end_date': date, 'start_time': '10:00', 'end_time': '11:00'}

    def test_save_to_selected_child(self):
        self.assertEqual(self.client.post(reverse('record:sleep_save'), self.data).status_code, 200)
        self.assertEqual(SleepRecord.objects.get().child, self.second)

    def test_inactive_blocked(self):
        self.member.is_active = False
        self.member.save()
        self.assertEqual(self.client.post(reverse('record:sleep_save'), self.data).status_code, 403)
        self.assertFalse(SleepRecord.objects.exists())


class DashboardIntegrationTests(ActiveMemberRecordTests):
    def test_both_pages_read_same_child(self):
        from .models import FeedingRecord, DiaperRecord
        from .summary import predictions
        now = timezone.now()
        # 첫째의 기록은 둘째 화면에 나타나지 않음
        FeedingRecord.objects.create(child=self.first, start_at=now-timedelta(minutes=15), amount_ml=432)
        FeedingRecord.objects.create(child=self.second, start_at=now-timedelta(minutes=10), amount_ml=123)
        DiaperRecord.objects.create(child=self.second, record_at=now-timedelta(minutes=5), diaper_type='both')
        for url in [reverse('home:Member_id', args=[self.member.pk]), reverse('record:dashboard')]:
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.context['child'], self.second)
            self.assertEqual(response.context['predictions']['feed']['detail'], '123 ml')
            self.assertEqual(response.context['predictions']['feed']['time'], '기록 부족')
            self.assertNotContains(response, '432 ml')
            self.assertNotContains(response, '13:30 ~ 14:00')
            self.assertEqual(response.context['daily_summary']['urine'], 1)
            self.assertEqual(response.context['daily_summary']['stool'], 1)
            self.assertContains(response, 'AI 모델 미연동')
        self.assertEqual(predictions(self.first)['feed']['detail'], '432 ml')
    
    def test_estimate_excludes_running_and_foreign_child(self):
        from .models import FeedingRecord
        from .summary import predictions
        now = timezone.now()
        for hours in [5, 3, 1]:
            FeedingRecord.objects.create(child=self.second, start_at=now-timedelta(hours=hours), amount_ml=100)
        FeedingRecord.objects.create(child=self.second, start_at=now, status='running')
        result = predictions(self.second)['feed']
        self.assertEqual(result['time'], timezone.localtime(now+timedelta(hours=1)).strftime('%m.%d %H:%M'))
        self.assertEqual(result['detail'], '100 ml')

    def test_foreign_child_rejected(self):
        owner = Member.objects.create(email='other-parent@example.test', nickname='other-parent', signup_type='father')
        other = Child.objects.create(member=owner, name='다른 아이', birth_date=timezone.localdate(), gender='unknown')
        for url in [reverse('home:Member_id', args=[self.member.pk]), reverse('record:dashboard')]:
            self.assertEqual(self.client.get(url, {'child_id': other.pk}).status_code, 404)
