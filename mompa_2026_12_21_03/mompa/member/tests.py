from unittest.mock import patch

from django.test import SimpleTestCase, override_settings

from . import invitations


@override_settings(FAMILY_INVITE_BACKEND=None, DEBUG=True)
class SignupScreenTests(SimpleTestCase):
    def test_pages(self):
        for path in ['/', '/demo/no-child/', '/demo/with-child/', '/member/login/']:
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 200)
        response = self.client.get('/member/signup/')
        self.assertContains(response, 'name="signup_type"', count=3)
        self.assertContains(response, 'name="relation"', count=11)
        self.assertContains(response, 'id="relations" hidden disabled')

    def test_no_provider(self):
        response = self.client.post('/member/invite_check/', {'invite_code': 'invalid'})
        self.assertFalse(response.json()['valid'])
        with self.assertRaises(invitations.InvalidInvite):
            invitations.request_access(None, 'invalid', '이모')

    @override_settings(FAMILY_INVITE_BACKEND='test.Backend')
    @patch('member.invitations._backend')
    def test_code_check_discloses_no_child(self, backend):
        backend.return_value.is_valid.return_value = True
        result = self.client.post('/member/invite_check/', {'invite_code': 'sample'}).json()
        self.assertEqual(set(result), {'valid', 'message'})
        self.assertTrue(result['valid'])
        backend.return_value.create_pending.assert_not_called()

    def test_restore_after_error(self):
        response = self.client.post('/member/signup/', {
            'signup_type': 'family', 'invite_code': 'sample', 'relation': '이모',
        })
        self.assertContains(response, 'value="sample"')
        self.assertContains(response, 'checked>', count=2)

    @override_settings(FAMILY_INVITE_BACKEND='test.Backend')
    @patch('member.views.Member.objects.filter')
    def test_invalid_choices(self, query):
        query.return_value.exists.return_value = False
        data = dict(nickname='test', email_id='test', email_domain='example.org',
                    password='River!37Plum', password_confirm='River!37Plum',
                    terms_agreed='1', age_confirmed='1')
        for fields, error in [
            ({}, '가입 유형을 하나'),
            ({'signup_type': ['mother', 'father']}, '가입 유형을 하나'),
            ({'signup_type': 'family', 'relation': '이모'}, '초대코드를 확인'),
            ({'signup_type': 'family', 'invite_code': 'sample'}, '관계를 하나 선택'),
            ({'signup_type': 'family', 'invite_code': 'sample', 'relation': '직접 입력',
              'custom_relation': '   '}, '관계를 1~30자'),
        ]:
            with self.subTest(fields=fields):
                response = self.client.post('/member/signup/', {**data, **fields})
                self.assertIn(error, response.context['error'])
