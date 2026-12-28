from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from child.models import Child
from member.models import Member
from .models import AllergyTest, AllergyResult, ExcludedFood, Reaction

class LiveAllergyTests(TestCase):
    def setUp(self):
        self.member=Member.objects.create(email='allergyparent@example.test',nickname='검사부모',signup_type='mother')
        self.child=Child.objects.create(member=self.member,name='첫째',birth_date=timezone.localdate(),gender='unknown')
        self.other=Child.objects.create(member=self.member,name='둘째',birth_date=timezone.localdate(),gender='unknown')
        session=self.client.session;session['session_id']=str(self.member.pk);session.save()
        self.client.get(reverse('allergy:home'),{'child_id':self.child.pk})
    def test_manual_confirmation_and_isolation(self):
        data={'selected_child_id':self.child.pk,'kind':'blood','day':timezone.localdate().isoformat(),'name':'밀','value':'0.32','klass':'0'}
        res=self.client.post(reverse('allergy:manual'),data)
        self.assertEqual(res.status_code,302)
        draft=res.url
        self.client.get(reverse('allergy:home'),{'child_id':self.other.pk})
        self.assertEqual(self.client.get(draft).status_code,404)
        self.client.get(reverse('allergy:home'),{'child_id':self.child.pk})
        self.assertEqual(self.client.post(draft,data).status_code,302)
        obj=AllergyTest.objects.get(child=self.child)
        self.assertEqual(AllergyResult.objects.get(test=obj).item_name,'밀')
        self.assertContains(self.client.get(reverse('allergy:tests')),'밀')
        self.client.get(reverse('allergy:home'),{'child_id':self.other.pk})
        self.assertNotContains(self.client.get(reverse('allergy:tests')),'밀')
    def test_excluded_and_reaction(self):
        data={'selected_child_id':self.child.pk,'name':'테스트재료','reason':'etc','start_date':timezone.localdate().isoformat()}
        self.assertEqual(self.client.post(reverse('allergy:home'),data).status_code,302)
        self.assertEqual(ExcludedFood.objects.get().child,self.child)
        now=timezone.localtime().strftime('%Y-%m-%dT%H:%M')
        res=self.client.post(reverse('allergy:reaction'),{'selected_child_id':self.child.pk,'food':'테스트음식','occurred_at':now,'symptom':'etc','seen_em':'1'})
        self.assertEqual(res.status_code,302)
        self.assertEqual(Reaction.objects.get().child,self.child)
        self.assertContains(self.client.get(reverse('allergy:clinic')),'테스트음식')
        self.client.get(reverse('allergy:home'),{'child_id':self.other.pk})
        self.assertEqual(self.client.post(reverse('allergy:home'),data).status_code,409)
        self.assertNotContains(self.client.get(reverse('allergy:home')),'테스트재료')

    def test_reaction_photo_is_private(self):
        from tempfile import TemporaryDirectory
        from io import BytesIO
        from PIL import Image
        from django.test import override_settings
        from django.core.files.uploadedfile import SimpleUploadedFile
        with TemporaryDirectory() as loc, override_settings(MEDIA_ROOT=loc):
            b=BytesIO(); Image.new('RGB',(16,16),'blue').save(b,'JPEG')
            photo=SimpleUploadedFile('reaction.jpg',b.getvalue(),content_type='image/jpeg')
            now=timezone.localtime().strftime('%Y-%m-%dT%H:%M')
            res=self.client.post(reverse('allergy:reaction'),{'selected_child_id':self.child.pk,'food':'테스트음식','occurred_at':now,'symptom':'etc','seen_em':'1','photo':photo})
            self.assertEqual(res.status_code,302)
            r=Reaction.objects.get(child=self.child)
            url=reverse('allergy:reaction_image',args=[r.public_id])
            self.assertContains(self.client.get(reverse('allergy:reactions')),url)
            self.assertEqual(self.client.get(url).status_code,200)
            self.assertEqual(self.client.get('/media/'+r.photo.name).status_code,404)
            self.client.get(reverse('allergy:home'),{'child_id':self.other.pk})
            self.assertEqual(self.client.get(url).status_code,404)
