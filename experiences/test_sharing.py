from django.test import TestCase
from django.urls import reverse

from .test_media import LearningMaterialsFixtures


class SharingTests(LearningMaterialsFixtures, TestCase):
    def setUp(self):
        super().setUp()
        self.sharing = reverse('experience_sharing', args=[self.lesson.pk])
        self.embed = reverse('embedded_experience', args=[self.lesson.pk])

    def test_sharing_is_owner_only_and_drafts_do_not_offer_live_codes(self):
        self.assertEqual(self.client.get(self.sharing).status_code, 302)
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(self.sharing).status_code, 403)
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(self.sharing).status_code, 404)
        self.client.force_login(self.teacher)
        response = self.client.get(self.sharing)
        self.assertRedirects(response, self.materials+'#share-lesson')
        self.assertEqual(response['X-Frame-Options'], 'DENY')
        self.assertEqual(self.client.get(self.embed).status_code, 404)

    def test_published_share_tools_and_generated_html_are_escaped(self):
        self.ready()
        self.lesson.title = 'Outlet "test" <script>alert(1)</script>'
        self.lesson.save()
        self.publish()
        response = self.client.get(self.sharing, {'format':'json'})
        code = response.json()['embed']
        self.assertIn('&quot;test&quot;', code)
        self.assertNotIn('<script>', code)
        self.assertIn(self.embed, code)
        self.assertNotIn('token=', code)
        self.assertIn('/share/', response.json()['url'])
        self.assertContains(self.client.get(self.materials), 'em-share-under-qr')
        self.assertRedirects(self.client.get(self.sharing), self.materials+'#share-lesson')

    def test_embed_is_only_a_public_teaser_and_opens_outside_frame(self):
        self.ready()
        self.lesson.explanation = ' '.join(['intro'] * 35) + ' PRIVATE_END_OF_STORY'
        self.lesson.save()
        self.publish()
        self.client.logout()
        response = self.client.get(self.embed)
        self.assertContains(response, 'Circuit breaker')
        self.assertContains(response, 'target="_blank"')
        self.assertContains(response, 'Open interactive experience')
        for secret in ['PRIVATE_END_OF_STORY', '/ar-assets/', '/learning-assets/', 'token=', '<model-viewer', 'csrfmiddlewaretoken']:
            self.assertNotContains(response, secret)
        self.assertNotIn('X-Frame-Options', response)
        self.assertIn('frame-ancestors https: http:', response['Content-Security-Policy'])
        self.assertIn('no-store', response['Cache-Control'])
        # Existing authenticated lesson and normal share page remain unframeable.
        self.assertEqual(self.client.get(reverse('shared_experience', args=[self.lesson.pk]))['X-Frame-Options'], 'DENY')

    def test_unpublishing_revokes_embed_and_cover(self):
        self.ready()
        self.publish()
        self.assertEqual(self.client.get(self.embed).status_code, 200)
        self.client.post(self.publish_url, {'action': 'unpublish'})
        self.client.logout()
        self.assertEqual(self.client.get(self.embed).status_code, 404)
        self.assertEqual(self.client.get(reverse('shared_experience_cover', args=[self.lesson.pk])).status_code, 404)

    def test_share_and_embed_do_not_change_lesson_and_reject_writes(self):
        self.ready()
        self.publish()
        before = self.lesson.updated_at
        self.assertEqual(self.client.post(self.sharing).status_code, 405)
        self.assertEqual(self.client.post(self.embed).status_code, 405)
        self.client.get(self.sharing)
        self.client.get(self.embed)
        self.lesson.refresh_from_db()
        self.assertEqual(self.lesson.updated_at, before)
        self.assertTrue(self.lesson.is_published)

    def test_quick_share_payload_is_published_owner_only(self):
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.get(self.sharing,{'format':'json'}).status_code,409)
        self.ready();self.publish()
        response=self.client.get(self.sharing,{'format':'json'})
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.json()['title'],self.lesson.title)
        self.assertIn('/share/',response.json()['url'])
        self.assertIn('<iframe',response.json()['embed'])
        self.assertIn('no-store',response['Cache-Control'])
        self.assertContains(self.client.get(self.materials),'data-quick-share')
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(self.sharing,{'format':'json'}).status_code,404)
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(self.sharing,{'format':'json'}).status_code,403)

    def test_share_button_is_below_qr_and_old_page_redirects(self):
        self.ready();self.publish()
        response=self.client.get(self.materials)
        html=response.content.decode()
        self.assertEqual(html.count('data-quick-share'),1)
        self.assertLess(html.index('class="em-qr"'),html.index('data-quick-share'))
        self.assertNotContains(response,'Share to LMS &amp; get embed code')
        self.assertNotContains(self.client.get(reverse('teacher_experiences')),'data-quick-share')
