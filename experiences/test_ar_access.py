from urllib.parse import parse_qs, urlsplit
from unittest.mock import patch

from django.core import signing
from django.test import RequestFactory, TestCase
from django.urls import reverse

from .ar_access import AR_TOKEN_MAX_AGE, AR_TOKEN_SALT, native_model_url
from .test_media import LearningMaterialsFixtures
from .illustration import breaker_glb


class NativeARTests(LearningMaterialsFixtures, TestCase):
    # Reuse the material fixtures without repeating their test methods here.
    def grant_url(self, user=None, asset=None):
        request=RequestFactory().get('/', HTTP_HOST='testserver')
        request.user=user or self.teacher
        return native_model_url(request,self.lesson,asset or self.model)

    def test_native_fetch_uses_expiring_grant_without_a_browser_cookie(self):
        self.ready()
        self.publish()
        url=self.grant_url(self.student)
        self.client.logout()
        response=self.client.get(url)
        self.assertEqual(response.status_code,200)
        self.assertEqual(response['Content-Type'],'model/gltf-binary')
        self.assertIn('no-store',response['Cache-Control'])
        self.assertEqual(b''.join(response.streaming_content),breaker_glb())

    def test_missing_tampered_or_wrong_asset_grants_are_rejected(self):
        self.ready()
        url=self.grant_url()
        path=reverse('native_ar_model',args=[self.model.pk])
        self.assertEqual(self.client.get(path).status_code,404)
        self.assertEqual(self.client.get(url+'tampered').status_code,404)
        token=parse_qs(urlsplit(url).query)['token'][0]
        self.assertEqual(self.client.get(reverse('native_ar_model',args=[self.photo.pk]),{'token':token}).status_code,404)
        self.assertEqual(self.client.get(reverse('shared_experience',args=[self.lesson.pk])).status_code,404)

    def test_expired_token_is_rejected(self):
        self.ready()
        with patch('django.core.signing.time.time',return_value=100000):
            url=self.grant_url()
        with patch('django.core.signing.time.time',return_value=100000+AR_TOKEN_MAX_AGE+1):
            self.assertEqual(self.client.get(url).status_code,404)

    def test_unpublish_or_asset_replacement_revokes_native_access(self):
        self.ready()
        self.publish()
        url=self.grant_url(self.student)
        self.client.post(self.publish_url,{'action':'unpublish'})
        self.assertEqual(self.client.get(url).status_code,404)
        self.lesson.refresh_from_db()
        owner_url=self.grant_url()
        self.model.active=False
        self.model.save(update_fields=['active'])
        self.assertEqual(self.client.get(owner_url).status_code,404)

    def test_private_model_capability_only_works_for_its_author(self):
        self.ready()
        self.assertEqual(self.client.get(self.grant_url(self.student)).status_code,404)
        response=self.client.get(self.grant_url())
        self.assertEqual(response.status_code,200)
        response.close()

    def test_public_preview_cannot_issue_a_native_model_grant(self):
        self.ready()
        self.publish()
        self.client.logout()
        response=self.client.get(reverse('shared_experience',args=[self.lesson.pk]))
        self.assertNotContains(response,'/ar-assets/')
        self.assertNotContains(response,'token=')
        self.assertEqual(self.client.get(reverse('refresh_ar_source',args=[self.lesson.pk])).status_code,302)

    def test_full_lesson_enables_android_and_apple_modes_and_refresh(self):
        self.ready()
        self.publish()
        self.client.force_login(self.student)
        response=self.client.get(self.learn_url)
        self.assertContains(response,'ar-modes="webxr scene-viewer quick-look"')
        self.assertContains(response,'/ar-assets/')
        self.assertContains(response,'js/lesson-ar.js')
        refreshed=self.client.get(reverse('refresh_ar_source',args=[self.lesson.pk]))
        self.assertEqual(refreshed.status_code,200)
        self.assertEqual(refreshed.json()['max_age'],AR_TOKEN_MAX_AGE)
        self.assertIn('no-store',refreshed['Cache-Control'])
        self.client.logout()
        response=self.client.get(refreshed.json()['url'])
        self.assertEqual(response.status_code,200)
        response.close()

    def test_disabled_user_or_changed_lesson_invalidates_grant(self):
        self.ready()
        self.publish()
        url=self.grant_url(self.student)
        self.student.is_active=False
        self.student.save(update_fields=['is_active'])
        self.assertEqual(self.client.get(url).status_code,404)
        self.lesson.explanation='Changed learning content'
        self.lesson.save()
        self.assertEqual(self.client.get(url).status_code,404)

    def test_pose_baked_into_signed_glb_preserves_binary_and_source(self):
        import json, struct
        self.ready();self.publish();self.client.force_login(self.student)
        endpoint=reverse('refresh_ar_source',args=[self.lesson.pk])
        response=self.client.get(endpoint,{'roll':'90','tilt':'-90'})
        self.assertEqual(response.status_code,200)
        url=response.json()['url']
        self.client.logout()
        response=self.client.get(url)
        data=b''.join(response.streaming_content)
        original=breaker_glb()
        n=struct.unpack_from('<I',data,12)[0];old_n=struct.unpack_from('<I',original,12)[0]
        doc=json.loads(data[20:20+n]);old=json.loads(original[20:20+old_n])
        root=doc['nodes'][doc['scenes'][0]['nodes'][0]]
        self.assertEqual(root['children'],old['scenes'][0]['nodes'])
        self.assertEqual(data[20+n:],original[20+old_n:])
        self.assertEqual(struct.unpack_from('<I',data,8)[0],len(data))
        self.assertEqual(len(doc['nodes']),len(old['nodes'])+len(old['scenes']))
        self.assertAlmostEqual(sum(x*x for x in root['rotation']),1)
        with self.model.file.open('rb') as source:self.assertEqual(source.read(),original)
        self.assertEqual(self.client.get(url.replace('token=','token=invalid')).status_code,404)

    def test_pose_validation_and_controls(self):
        self.ready();self.client.force_login(self.teacher)
        endpoint=reverse('refresh_ar_source',args=[self.lesson.pk])
        for value in ['181','-181','nan','1.5','infinity']:
            self.assertEqual(self.client.get(endpoint,{'roll':value}).status_code,400)
        self.assertContains(self.client.get(self.learn_url),'Find the perfect angle.')
        self.assertContains(self.client.get(self.learn_url),'model-pose.js')

    def test_quaternion_rotates_z_axis_and_animated_roots_stay_addressable(self):
        import json,struct
        from .ar_access import oriented_glb,rotation_quaternion
        q=rotation_quaternion((0,0,90))
        self.assertAlmostEqual(q[2],2**-.5)
        self.assertAlmostEqual(q[3],2**-.5)
        doc={'asset':{'version':'2.0'},'scenes':[{'nodes':[0]},{'nodes':[0]}],'nodes':[{'name':'original'}], 'animations':[{'channels':[{'target':{'node':0,'path':'rotation'}}]}]}
        raw=json.dumps(doc).encode();raw+=b' '*((-len(raw))%4)
        glb=struct.pack('<4sIIII',b'glTF',2,len(raw)+20,len(raw),0x4e4f534a)+raw
        result=oriented_glb(glb,(90,0,0));n=struct.unpack_from('<I',result,12)[0]
        changed=json.loads(result[20:20+n]);self.assertEqual(changed['nodes'][0],doc['nodes'][0])
        self.assertEqual(changed['animations'],doc['animations'])
        self.assertNotEqual(changed['scenes'][0]['nodes'],changed['scenes'][1]['nodes'])
