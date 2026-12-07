from django.urls import reverse
from django.core.files.base import ContentFile
from django.test import TestCase

from .models import ExperienceAsset, ModelHotspot
from .test_media import LearningMaterialsFixtures
from .illustration import breaker_glb


class HotspotTests(LearningMaterialsFixtures, TestCase):
    def setUp(self):
        super().setUp()
        self.ready()
        self.url=reverse('experience_hotspots',args=[self.lesson.pk])
        self.payload={'model_id':str(self.model.pk),'position':'[0, 0.05, 0.03]','normal':'[0, 0, 1]',
            'label':'Operating handle','explanation':'Identify the visible handle.','resource_url':'https://www.youtube.com/watch?v=example','resource_label':'Watch the explanation'}
        self.client.force_login(self.teacher)

    def save_point(self, **changes):
        return self.client.post(self.url,dict(self.payload,**changes))

    def test_teacher_can_create_edit_and_preview_a_point(self):
        self.assertContains(self.client.get(self.url),'Give every part a story.')
        self.assertEqual(self.save_point().status_code,302)
        point=self.model.hotspots.get()
        self.assertEqual(point.normal,[0,0,1])
        self.assertContains(self.client.get(self.learn_url),'Operating handle')
        self.assertContains(self.client.get(reverse('learner_image_ar',args=[self.lesson.pk])),'Operating handle')
        self.save_point(hotspot_id=str(point.pk),label='Handle label',normal='[0,0,2]')
        point.refresh_from_db()
        self.assertEqual(point.label,'Handle label')
        self.assertEqual(point.normal,[0,0,1])
        self.assertEqual(self.model.hotspots.count(),1)

    def test_editing_and_removing_unpublish_the_lesson(self):
        self.publish()
        self.save_point()
        self.lesson.refresh_from_db()
        self.assertFalse(self.lesson.is_published)
        self.publish()
        point=self.model.hotspots.get()
        self.client.post(self.url,{'action':'remove','model_id':str(self.model.pk),'hotspot_id':str(point.pk)})
        self.lesson.refresh_from_db()
        self.assertFalse(self.lesson.is_published)
        self.assertFalse(self.model.hotspots.exists())

    def test_vectors_and_links_are_validated(self):
        for changes in [{'position':'[1,2]'}, {'position':'[NaN,0,1]'}, {'position':'[true,0,1]'}, {'position':'[10001,0,1]'},
                {'normal':'[0,0,0]'}, {'resource_url':'javascript:alert(1)'}, {'resource_url':'http://example.com'},
                {'resource_url':'https://name:secret@example.com'}, {'label':'x'*81}]:
            with self.subTest(changes=changes):
                self.assertEqual(self.save_point(**changes).status_code,200)
                self.assertFalse(self.model.hotspots.exists())

    def test_other_teacher_student_and_anonymous_cannot_edit(self):
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(self.url).status_code,404)
        self.assertEqual(self.save_point().status_code,404)
        self.client.force_login(self.student)
        self.assertEqual(self.save_point().status_code,403)
        self.client.logout()
        self.assertEqual(self.save_point().status_code,302)

    def test_replacement_does_not_reuse_old_coordinates(self):
        self.save_point()
        old=self.model.hotspots.get()
        self.model.active=False
        self.model.save(update_fields=['active'])
        replacement=ExperienceAsset.objects.create(experience=self.lesson,kind='model',file=ContentFile(breaker_glb(),name='replacement.glb'))
        self.assertNotContains(self.client.get(self.learn_url),'Identify the visible handle.')
        self.assertContains(self.client.get(self.url),'Your first discovery starts with a tap.')
        self.save_point(label='Stale point')
        self.assertFalse(replacement.hotspots.exists())
        self.assertTrue(ModelHotspot.objects.filter(pk=old.pk).exists())

    def test_ordering_and_twenty_point_limit(self):
        for index in range(20):
            self.save_point(label=f'Point {index+1}')
        self.assertEqual(self.model.hotspots.count(),20)
        self.assertContains(self.save_point(label='Too many'),'Keep up to 20 hotspots')
        last=self.model.hotspots.last()
        self.client.post(self.url,{'action':'up','model_id':str(self.model.pk),'hotspot_id':str(last.pk)})
        self.assertEqual(list(self.model.hotspots.all())[-2].pk,last.pk)
        self.assertEqual(self.client.post(self.url,{'action':'remove','model_id':str(self.model.pk),'hotspot_id':'bad-id'}).status_code,404)

    def test_public_preview_never_contains_hotspot_explanations(self):
        self.save_point(explanation='Private hotspot explanation for registered learners.')
        self.publish()
        self.client.logout()
        self.assertNotContains(self.client.get(reverse('shared_experience',args=[self.lesson.pk])),'Private hotspot explanation')
        self.client.force_login(self.student)
        self.assertContains(self.client.get(self.learn_url),'Private hotspot explanation')

    def test_stored_text_is_safe_json_and_not_executable_markup(self):
        self.save_point(label='<img src=x onerror=alert(1)>',explanation='</script><script>alert(1)</script>')
        response=self.client.get(self.learn_url)
        self.assertNotContains(response,'</script><script>alert(1)</script>')
        self.assertContains(response,'\\u003C/script\\u003E')

    def test_cannot_update_a_point_from_another_model(self):
        self.save_point()
        point=self.model.hotspots.get()
        other_model=ExperienceAsset.objects.create(experience=self.lesson,kind='model',file=ContentFile(breaker_glb(),name='other.glb'))
        response=self.save_point(model_id=str(other_model.pk),hotspot_id=str(point.pk))
        self.assertEqual(response.status_code,404)
