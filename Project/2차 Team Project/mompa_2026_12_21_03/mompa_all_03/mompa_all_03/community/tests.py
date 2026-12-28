from datetime import timedelta
from unittest.mock import patch

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from child.models import Child
from member.models import Member
from .models import BabyObservation


class SelectedChildTests(TestCase):
    def setUp(self):
        self.member = Member.objects.create(email='parent@example.test', nickname='parent', signup_type='mother')
        birth = timezone.localdate()
        self.first = Child.objects.create(member=self.member, name='첫째', birth_date=birth-timedelta(days=200), gender='unknown')
        self.second = Child.objects.create(member=self.member, name='둘째', birth_date=birth-timedelta(days=60), gender='unknown')
        session = self.client.session
        session['session_id'] = str(self.member.pk)
        session.save()
        self.url = reverse('community:care_status')
        self.client.get(self.url, {'child_id': self.second.pk})

    def test_selected_child_note(self):
        BabyObservation.objects.create(child=self.first, body='첫째 기록')
        self.assertEqual(self.client.post(self.url, {'observation': '둘째 기록'}).status_code, 302)
        self.assertEqual(BabyObservation.objects.get(body='둘째 기록').child, self.second)
        response = self.client.get(self.url)
        self.assertEqual(response.context['child'], self.second)
        self.assertEqual(list(response.context['notes'].values_list('body', flat=True)), ['둘째 기록'])
        self.assertEqual(len(response.context['children']), 2)

    @patch('community.views.get_ai_counsel_reply', return_value='테스트 응답')
    def test_ai_age_for_unmatched_question(self, mock_reply):
        response = self.client.post(reverse('community:ai_counsel_chat'), {'question': '테스트질문xyz123'})
        self.assertEqual(response.status_code, 200)
        text = mock_reply.call_args.args[0]
        self.assertIn('생후 60일', text)
        self.assertNotIn(self.second.name, text)

    def test_other_child_rejected(self):
        other = Member.objects.create(email='other@example.test', nickname='other', signup_type='father')
        child = Child.objects.create(member=other, name='다른 아이', birth_date=timezone.localdate(), gender='unknown')
        self.assertEqual(self.client.get(self.url, {'child_id': child.pk}).status_code, 404)
