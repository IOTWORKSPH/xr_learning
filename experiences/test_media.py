import io
import msgpack
from PIL import Image
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from .asset_validation import photo_file, glb_file, target_file
from .illustration import breaker_glb
from .models import Experience, ExperienceAsset


class LearningMaterialsFixtures:
    def setUp(self):
        self.settings_override = override_settings(STORAGES={'default': {'BACKEND':'django.core.files.storage.InMemoryStorage'}, 'staticfiles':{'BACKEND':'django.contrib.staticfiles.storage.StaticFilesStorage'}})
        self.settings_override.enable()
        self.addCleanup(self.settings_override.disable)
        users = get_user_model()
        self.teacher = users.objects.create_user(username='author', role='teacher')
        self.other = users.objects.create_user(username='other', role='teacher')
        self.student = users.objects.create_user(username='learner', role='student')
        self.lesson = Experience.objects.create(educator=self.teacher, title='Circuit breaker', explanation='Learn the visible parts.', trigger_type='both')
        output = io.BytesIO()
        Image.new('RGB', (80, 100), '#dce9c7').save(output, 'PNG')
        self.photo_bytes = output.getvalue()
        self.photo = ExperienceAsset.objects.create(experience=self.lesson, kind='photo', file=photo_file(ContentFile(self.photo_bytes)))
        self.materials = reverse('experience_assets', args=[self.lesson.pk])
        self.publish_url = reverse('experience_publish', args=[self.lesson.pk])
        self.learn_url = reverse('learner_experience', args=[self.lesson.pk])

    def ready(self):
        self.model = ExperienceAsset.objects.create(experience=self.lesson, kind='model', illustrative=True, file=glb_file(ContentFile(breaker_glb())))
        self.target = ExperienceAsset.objects.create(experience=self.lesson, kind='target', source_photo=self.photo, file=ContentFile(b'test', name='test.mind'))

    def publish(self):
        self.client.force_login(self.teacher)
        self.client.post(self.publish_url, {'reviewed':'yes'})
        self.lesson.refresh_from_db()


class LearningMaterialsTests(LearningMaterialsFixtures, TestCase):
    def test_actual_photo_and_self_contained_model_validation(self):
        self.assertTrue(photo_file(ContentFile(self.photo_bytes)).read().startswith(b'\xff\xd8'))
        self.assertEqual(glb_file(ContentFile(breaker_glb())).read(), breaker_glb())
        for validator, value in [(photo_file,b'<svg></svg>'), (glb_file,b'not glb'), (target_file,b'not target'), (target_file,msgpack.packb({'v':2,'dataList':[False]}))]:
            with self.subTest(validator=validator.__name__, value=value), self.assertRaises(ValidationError):
                validator(ContentFile(value))

    def test_private_lesson_and_assets_require_owner(self):
        asset_url = reverse('experience_asset_file', args=[self.photo.pk])
        self.assertEqual(self.client.get(asset_url).status_code,302)
        for user in [self.student,self.other]:
            self.client.force_login(user)
            self.assertEqual(self.client.get(self.learn_url).status_code,404)
            self.assertEqual(self.client.get(asset_url).status_code,404)
        self.client.force_login(self.teacher)
        self.assertContains(self.client.get(self.materials),'Start with what you have.')
        self.assertContains(self.client.get(self.learn_url),'Circuit breaker')
        response = self.client.get(asset_url)
        self.assertEqual(response.status_code,200)
        self.assertEqual(response['Cache-Control'],'private, no-store')
        response.close()

    def test_publish_requires_real_materials_and_explicit_review(self):
        self.publish()
        self.assertFalse(self.lesson.is_published)
        self.ready()
        self.client.post(self.publish_url)
        self.lesson.refresh_from_db()
        self.assertFalse(self.lesson.is_published)
        self.publish()
        self.assertTrue(self.lesson.is_published)
        self.client.force_login(self.student)
        self.assertContains(self.client.get(self.learn_url),'Approximate exterior')
        self.assertContains(self.client.get(reverse('student_workspace')),'Circuit breaker')
        self.assertContains(self.client.get(reverse('learner_image_ar',args=[self.lesson.pk])),'Start camera')

    def test_unpublish_revokes_link_and_asset_access(self):
        self.ready()
        self.publish()
        self.client.post(self.publish_url, {'action':'unpublish'})
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(self.learn_url).status_code,404)
        self.assertEqual(self.client.get(reverse('experience_asset_file',args=[self.model.pk])).status_code,404)

    def test_asset_removal_unpublishes_and_invalidates_target(self):
        self.ready()
        self.publish()
        self.client.post(reverse('experience_remove_asset',args=[self.lesson.pk,self.photo.pk]))
        self.lesson.refresh_from_db()
        self.target.refresh_from_db()
        self.assertFalse(self.lesson.is_published)
        self.assertFalse(self.target.active)
        self.assertEqual(self.client.get(reverse('experience_asset_file',args=[self.photo.pk])).status_code,404)

    def test_target_cannot_use_another_teachers_photo(self):
        self.client.force_login(self.other)
        other_lesson=Experience.objects.create(educator=self.other,title='Other')
        payload=msgpack.packb({'v':2,'dataList':[{'targetImage':{'width':80,'height':100},'matchingData':[1],'trackingData':[1]}]})
        response=self.client.post(reverse('experience_assets',args=[other_lesson.pk]),{'source_photo':str(self.photo.pk),'target':SimpleUploadedFile('target.mind',payload)},HTTP_X_REQUESTED_WITH='fetch')
        self.assertEqual(response.status_code,400)
        self.assertEqual(other_lesson.assets.count(),0)

    def test_upload_saves_normalized_photo_and_model_and_unpublishes(self):
        self.ready()
        self.publish()
        response=self.client.post(self.materials,{'photos':SimpleUploadedFile('camera.jfif',self.photo_bytes),'model':SimpleUploadedFile('breaker.glb',breaker_glb()),'illustrative':'on'})
        self.assertEqual(response.status_code,302)
        self.lesson.refresh_from_db()
        self.assertFalse(self.lesson.is_published)
        self.assertEqual(self.lesson.assets.filter(active=True,kind='photo').count(),2)
        self.assertEqual(self.lesson.assets.filter(active=True,kind='model').count(),1)

    def test_other_author_cannot_edit_or_publish(self):
        self.client.force_login(self.other)
        self.assertEqual(self.client.post(self.publish_url,{'reviewed':'yes'}).status_code,404)
        self.assertEqual(self.client.get(self.materials).status_code,404)
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(self.materials).status_code,403)

    def test_qr_is_an_owner_only_png_link_and_publish_is_post_only(self):
        self.client.force_login(self.teacher)
        response=self.client.get(reverse('experience_qr',args=[self.lesson.pk]))
        self.assertEqual(response['Content-Type'],'image/png')
        self.assertTrue(b''.join(response.streaming_content).startswith(b'\x89PNG'))
        self.assertEqual(self.client.get(self.publish_url).status_code,405)

    def test_guide_links_and_no_private_lesson_in_student_catalog(self):
        self.client.force_login(self.teacher)
        self.assertContains(self.client.get(reverse('teacher_guide')),'selected flat picture')
        self.client.force_login(self.student)
        self.assertNotContains(self.client.get(reverse('student_workspace')),'Circuit breaker')

    def test_editing_story_unpublishes(self):
        self.ready()
        self.publish()
        self.client.post(reverse('experience_edit',args=[self.lesson.pk]), {'title':'Circuit breaker updated','explanation':'A reviewed learning story.','trigger_type':'both','action':'finish'})
        self.lesson.refresh_from_db()
        self.assertFalse(self.lesson.is_published)
        self.assertEqual(self.lesson.title,'Circuit breaker updated')

    def test_new_learner_selects_role_before_returning_to_qr_lesson(self):
        new_user=get_user_model().objects.create_user(username='new')
        self.client.force_login(new_user)
        self.assertRedirects(self.client.get(self.learn_url),reverse('onboarding'))
        response=self.client.post(reverse('onboarding'),{'role':'student'})
        self.assertRedirects(response,self.learn_url,fetch_redirect_response=False)

    def test_published_share_has_public_teaser_but_full_assets_require_login(self):
        self.lesson.explanation = ' '.join(['Public introduction'] * 30) + ' PRIVATE_END_OF_STORY'
        self.lesson.save()
        self.ready()
        self.publish()
        self.client.logout()
        share_url = reverse('shared_experience',args=[self.lesson.pk])
        response = self.client.get(share_url)
        self.assertContains(response,'Circuit breaker')
        self.assertContains(response,'Sign in to explore')
        self.assertNotContains(response,'PRIVATE_END_OF_STORY')
        self.assertNotContains(response,'<model-viewer')
        self.assertNotContains(response,reverse('experience_asset_file',args=[self.model.pk]))
        self.assertIn('no-store',response['Cache-Control'])
        self.assertRedirects(self.client.get(self.learn_url),share_url)
        self.assertRedirects(self.client.get(reverse('learner_image_ar',args=[self.lesson.pk])),reverse('account_login')+'?next='+reverse('learner_image_ar',args=[self.lesson.pk]),fetch_redirect_response=False)
        for asset in [self.photo,self.model,self.target]:
            self.assertEqual(self.client.get(reverse('experience_asset_file',args=[asset.pk])).status_code,302)
        cover = self.client.get(reverse('shared_experience_cover',args=[self.lesson.pk]))
        self.assertEqual(cover.status_code,200)
        self.assertIn('no-store',cover['Cache-Control'])
        image=Image.open(io.BytesIO(b''.join(cover.streaming_content)))
        self.assertLessEqual(image.width,640)
        self.assertLessEqual(image.height,480)

    def test_draft_and_unpublished_preview_and_cover_return_404(self):
        share=reverse('shared_experience',args=[self.lesson.pk])
        cover=reverse('shared_experience_cover',args=[self.lesson.pk])
        self.assertEqual(self.client.get(share).status_code,404)
        self.assertEqual(self.client.get(cover).status_code,404)
        self.ready()
        self.publish()
        self.client.post(self.publish_url,{'action':'unpublish'})
        self.client.logout()
        self.assertEqual(self.client.get(share).status_code,404)
        self.assertEqual(self.client.get(cover).status_code,404)

    def test_publish_provides_preview_link_and_qr_encodes_it(self):
        from unittest.mock import patch
        self.ready()
        self.client.force_login(self.teacher)
        response=self.client.post(self.publish_url,{'reviewed':'yes'})
        self.assertEqual(response.url,self.materials+'#share-lesson')
        response=self.client.get(self.materials)
        share_url=reverse('shared_experience',args=[self.lesson.pk])
        self.assertContains(response,'data-quick-share')
        payload=self.client.get(reverse('experience_sharing',args=[self.lesson.pk]),{'format':'json'}).json()
        self.assertEqual(payload['url'],'http://testserver'+share_url)
        self.assertContains(response,'Copy link')
        with patch('experiences.media_views.qrcode.make') as make:
            self.client.get(reverse('experience_qr',args=[self.lesson.pk]))
            make.assert_called_once_with('http://testserver'+share_url)

    def test_account_login_and_signup_keep_shared_lesson_destination(self):
        self.ready()
        self.publish()
        self.client.logout()
        login_url=reverse('account_login')+'?next='+self.learn_url
        response=self.client.get(login_url)
        self.assertContains(response,'name="next" value="'+self.learn_url+'"')
        self.assertContains(response,reverse('account_signup')+'?next='+self.learn_url)
        response=self.client.get(reverse('account_signup')+'?next='+self.learn_url)
        self.assertContains(response,'name="next" value="'+self.learn_url+'"')
        self.assertContains(response,reverse('account_login')+'?next='+self.learn_url)

    def test_signed_in_teacher_can_read_a_published_shared_lesson(self):
        self.ready()
        self.publish()
        self.client.force_login(self.other)
        self.assertContains(self.client.get(self.learn_url),'Circuit breaker')
        self.assertContains(self.client.get(reverse('shared_experience',args=[self.lesson.pk])),'Open full lesson')

    def test_email_signup_returns_new_student_to_shared_full_lesson(self):
        self.ready()
        self.publish()
        self.client.logout()
        response=self.client.post(reverse('account_signup'),{'email':'shared-learner@example.com','password1':'A-strong-password-572!','password2':'A-strong-password-572!','next':self.learn_url})
        self.assertRedirects(response,self.learn_url,fetch_redirect_response=False)
        self.assertRedirects(self.client.get(response.url),reverse('onboarding'))
        response=self.client.post(reverse('onboarding'),{'role':'student'})
        self.assertRedirects(response,self.learn_url)

    def test_email_login_returns_existing_student_to_full_shared_lesson(self):
        self.student.email='student-share@example.com'
        self.student.set_password('A-strong-password-572!')
        self.student.save()
        self.ready()
        self.publish()
        self.client.logout()
        response=self.client.post(reverse('account_login'),{'login':self.student.email,'password':'A-strong-password-572!','next':self.learn_url})
        self.assertRedirects(response,self.learn_url)
