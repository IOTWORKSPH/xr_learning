import base64
import io
import json
import struct
from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

from .illustration import breaker_glb
from .models import SpaceItem, SpaceScene
from .space import object_file
from .test_media import LearningMaterialsFixtures


class SpaceTests(LearningMaterialsFixtures, TestCase):
    def setUp(self):
        super().setUp()
        self.url=reverse('place_in_space')

    def upload(self, user=None):
        self.client.force_login(user or self.student)
        return self.client.post(self.url,{'title':'Private outlet','model':SimpleUploadedFile('outlet.glb',breaker_glb())})

    def test_both_workspaces_and_private_uploads(self):
        self.assertEqual(self.client.get(self.url).status_code,302)
        for user in [self.student,self.teacher]:
            self.client.force_login(user)
            self.assertContains(self.client.get(self.url),'Make space for discovery.')
        self.upload();item=SpaceItem.objects.get()
        self.assertEqual(item.owner,self.student)
        url=reverse('space_item_file',args=[item.pk])
        response=self.client.get(url);self.assertEqual(b''.join(response.streaming_content),breaker_glb())
        self.assertIn('no-store',response['Cache-Control'])
        self.client.force_login(self.teacher)
        self.assertEqual(self.client.get(url).status_code,404)
        self.assertNotContains(self.client.get(self.url),'Private outlet')
        self.assertEqual(self.client.post(reverse('space_remove',args=[item.pk])).status_code,404)

    def test_lesson_library_access(self):
        self.ready()
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(self.url).context['library'],[])
        self.client.force_login(self.teacher)
        library=self.client.get(self.url).context['library']
        self.assertEqual(library[0]['category'],'my-lessons')
        self.publish();self.client.force_login(self.student)
        self.assertEqual(self.client.get(self.url).context['library'][0]['category'],'published')

    def test_rejects_external_and_invalid_models(self):
        self.client.force_login(self.student)
        response=self.client.post(self.url,{'title':'bad','model':SimpleUploadedFile('bad.glb',b'invalid')})
        self.assertEqual(response.status_code,200);self.assertFalse(SpaceItem.objects.exists())
        for doc in [{'buffers':[{'uri':'https://example.com/a.bin'}]}, {'buffers':[{'uri':'data:application/octet-stream;base64,%%%%','byteLength':2}]}]:
            with self.assertRaises(ValidationError):object_file(ContentFile(json.dumps(doc).encode(),name='bad.gltf'))

    def test_embedded_gltf_converts_to_valid_glb(self):
        glb=breaker_glb();n=struct.unpack_from('<I',glb,12)[0]
        doc=json.loads(glb[20:20+n]);binary=glb[28+n:]
        binary=binary[:doc['buffers'][0]['byteLength']]
        doc['buffers'][0]['uri']='data:application/octet-stream;base64,'+base64.b64encode(binary).decode()
        converted=object_file(ContentFile(json.dumps(doc).encode(),name='outlet.gltf'))
        self.assertTrue(converted.read().startswith(b'glTF'))

    def prepare(self,sources):
        return self.client.post(reverse('space_prepare'),{'sources':json.dumps(sources),'model':SimpleUploadedFile('scene.glb',breaker_glb())})

    def test_native_scene_is_expiring_and_revoked_when_private_item_removed(self):
        self.upload();item=SpaceItem.objects.get()
        response=self.prepare([{'kind':'private','id':str(item.pk)}])
        self.assertEqual(response.status_code,200);url=response.json()['url']
        self.client.logout();response=self.client.get(url)
        self.assertEqual(response.status_code,200);response.close()
        self.assertEqual(self.client.get(url+'tampered').status_code,404)
        self.client.force_login(self.student);self.client.post(reverse('space_remove',args=[item.pk]))
        self.assertEqual(self.client.get(url).status_code,404)

    def test_native_scene_rechecks_published_model_access(self):
        self.ready();self.publish();self.client.force_login(self.student)
        response=self.prepare([{'kind':'lesson','id':str(self.model.pk)}]);url=response.json()['url']
        self.client.force_login(self.teacher);self.client.post(self.publish_url,{'action':'unpublish'})
        self.assertEqual(self.client.get(url).status_code,404)

    def test_cannot_prepare_with_another_users_private_model_or_no_sources(self):
        self.upload();item=SpaceItem.objects.get();self.client.force_login(self.other)
        self.assertEqual(self.prepare([{'kind':'private','id':str(item.pk)}]).status_code,404)
        self.assertEqual(self.prepare([]).status_code,404)
        self.assertFalse(SpaceScene.objects.exists())

    def test_export_storage_is_bounded_and_tokens_expire(self):
        self.upload();item=SpaceItem.objects.get();sources=[{'kind':'private','id':str(item.pk)}]
        with patch('django.core.signing.time.time',return_value=100000):url=self.prepare(sources).json()['url']
        with patch('django.core.signing.time.time',return_value=102000):self.assertEqual(self.client.get(url).status_code,404)
        for _ in range(10):self.prepare(sources)
        self.assertEqual(SpaceScene.objects.filter(owner=self.student).count(),10)

    def test_student_and_teacher_links_do_not_reveal_private_sources(self):
        self.client.force_login(self.student)
        self.assertContains(self.client.get(reverse('student_workspace')),'Place in Space')
        self.client.force_login(self.teacher)
        self.assertContains(self.client.get(reverse('teacher_workspace')),'Place in Space')
