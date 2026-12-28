from io import BytesIO
from tempfile import TemporaryDirectory
from PIL import Image
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from django.core.files.uploadedfile import SimpleUploadedFile
from child.models import Child
from member.models import Member
from .models import Photo

class LiveAlbumTests(TestCase):
    def setUp(self):
        tmp=TemporaryDirectory(); self.addCleanup(tmp.cleanup)
        patch=override_settings(MEDIA_ROOT=tmp.name); patch.enable(); self.addCleanup(patch.disable)
        self.member=Member.objects.create(email='albumparent@example.test',nickname='앨범부모',signup_type='mother')
        self.child=Child.objects.create(member=self.member,name='첫째',birth_date=timezone.localdate(),gender='unknown')
        self.other=Child.objects.create(member=self.member,name='둘째',birth_date=timezone.localdate(),gender='unknown')
        session=self.client.session;session['session_id']=str(self.member.pk);session.save()
        self.client.get(reverse('album:home'),{'child_id':self.child.pk})
    def test_upload_read_trash_and_child_isolation(self):
        b=BytesIO(); Image.new('RGB',(16,16),'red').save(b,'JPEG')
        f=SimpleUploadedFile('test.jpg',b.getvalue(),content_type='image/jpeg')
        response=self.client.post(reverse('album:upload'),{'images':f,'selected_child_id':self.child.pk})
        self.assertEqual(response.status_code,200)
        p=Photo.objects.get(child=self.child)
        image=reverse('album:photo_image',args=[p.public_id])
        detail=reverse('album:photo',args=[p.public_id])
        self.assertEqual(self.client.get(image).status_code,200)
        self.assertContains(self.client.get(detail),image)
        self.assertEqual(self.client.get(reverse('album:calendar')).status_code,200)
        self.assertEqual(self.client.get(reverse('album:day',args=[timezone.localdate().isoformat()])).status_code,200)
        self.client.get(reverse('album:home'),{'child_id':self.other.pk})
        self.assertEqual(self.client.get(image).status_code,404)
        self.assertEqual(self.client.post(detail,{'selected_child_id':self.child.pk,'trash':p.public_id}).status_code,409)
        self.client.get(reverse('album:home'),{'child_id':self.child.pk})
        self.assertEqual(self.client.post(detail,{'selected_child_id':self.child.pk,'trash':p.public_id}).status_code,302)
        self.assertEqual(self.client.get(image).status_code,404)
        self.assertContains(self.client.get(reverse('album:trash')),'1')
        self.client.post(reverse('album:trash'),{'selected_child_id':self.child.pk,'action':'restore','photo':str(p.public_id)})
        self.assertEqual(self.client.get(image).status_code,200)
        self.assertEqual(self.client.get('/media/'+p.image.name).status_code,404)
