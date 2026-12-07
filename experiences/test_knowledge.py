from django.test import TestCase
from django.urls import reverse
from .test_media import LearningMaterialsFixtures
from .models import KnowledgeCheck, CheckQuestion, KnowledgeAttempt
from .knowledge import QuestionForm

class KnowledgeTests(LearningMaterialsFixtures, TestCase):
    def setUp(self):
        super().setUp()
        self.editor=reverse('knowledge_editor',args=[self.lesson.pk])
        self.check_url=reverse('knowledge_check',args=[self.lesson.pk])
        self.data={'prompt':'Which part rotates?','option_a':'Stator','option_b':'Rotor','correct_choice':'1','explanation':'Secret feedback after submission','hint':'Think about movement.'}
    def create_check(self):
        self.client.force_login(self.teacher)
        self.client.post(self.editor,self.data)
        self.assessment=KnowledgeCheck.objects.get(experience=self.lesson)
        self.question=self.assessment.questions.get()
        self.lesson.is_published=True
        self.lesson.save()
    def answers(self,value='1'):
        return {'revision':str(self.assessment.revision),'question_'+str(self.question.pk):value,'score':'999'}
    def test_optional_publish_and_editor_links(self):
        self.ready();self.publish()
        self.assertTrue(self.lesson.is_published)
        self.assertContains(self.client.get(self.materials),'Create or edit knowledge check')
        self.assertFalse(KnowledgeCheck.objects.exists())
        self.assertContains(self.client.get(self.editor),'Create a question.')
        self.assertFalse(KnowledgeCheck.objects.exists())
    def test_authoring_permissions_and_validation(self):
        self.assertEqual(self.client.get(self.editor).status_code,302)
        self.client.force_login(self.student)
        self.assertEqual(self.client.post(self.editor,self.data).status_code,403)
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(self.editor).status_code,404)
        for changes in [{'option_b':'stator'},{'option_b':''},{'correct_choice':'3'},{'option_d':'Other'}]:
            self.assertFalse(QuestionForm(dict(self.data,**changes)).is_valid())
    def test_edit_hide_and_delete_rotate_revision(self):
        self.create_check();old=self.assessment.revision
        self.client.post(self.editor,dict(self.data,question_id=str(self.question.pk),prompt='Updated question'))
        self.assessment.refresh_from_db();self.lesson.refresh_from_db()
        self.assertNotEqual(old,self.assessment.revision);self.assertFalse(self.lesson.is_published)
        self.client.post(self.editor,{'action':'settings'})
        self.assessment.refresh_from_db();self.assertFalse(self.assessment.enabled)
        self.client.post(self.editor,{'action':'remove','question_id':str(self.question.pk)})
        self.assertFalse(self.assessment.questions.exists())
        self.client.post(self.editor,{'action':'settings','enabled':'yes'})
        self.assessment.refresh_from_db();self.assertFalse(self.assessment.enabled)
    def test_answer_keys_private_until_submission_and_grading(self):
        self.create_check();self.client.force_login(self.student)
        response=self.client.get(self.check_url)
        self.assertContains(response,'Which part rotates?');self.assertNotContains(response,'Secret feedback')
        self.assertNotContains(response,'correct_choice')
        self.assertContains(self.client.get(self.learn_url),'Try the knowledge check')
        response=self.client.post(self.check_url,self.answers(),follow=True)
        self.assertContains(response,'Secret feedback after submission')
        attempt=KnowledgeAttempt.objects.get();self.assertEqual((attempt.score,attempt.total),(1,1))
        self.assertContains(self.client.get(reverse('student_learning')),'Best score')
        self.client.post(self.check_url,self.answers('0'))
        self.assertEqual(KnowledgeAttempt.objects.count(),2)
        self.assertEqual(self.client.get(reverse('student_learning')).context['teacher_checks'][0]['best'],1)
    def test_invalid_or_stale_submission_not_saved(self):
        self.create_check();self.client.force_login(self.student)
        for payload in [self.answers('90'),{'revision':str(self.assessment.revision)}]:
            self.assertEqual(self.client.post(self.check_url,payload).status_code,200)
        self.assertEqual(self.client.post(self.check_url,dict(self.answers(),revision='old')).status_code,409)
        self.assertFalse(KnowledgeAttempt.objects.exists())
    def test_preview_does_not_save_and_access_is_scoped(self):
        self.create_check()
        self.assertContains(self.client.post(self.check_url,self.answers()),'preview result only')
        self.assertFalse(KnowledgeAttempt.objects.exists())
        self.client.force_login(self.student)
        response=self.client.post(self.check_url,self.answers())
        result_url=response.url
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(result_url).status_code,404)
        self.client.force_login(self.teacher)
        self.client.post(self.editor,dict(self.data,question_id=str(self.question.pk)))
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(self.check_url).status_code,404)
        self.lesson.refresh_from_db();self.lesson.is_published=True;self.lesson.save()
        self.assertEqual(self.client.get(result_url).status_code,404)
        self.assertEqual(self.client.get(reverse('student_learning')).context['teacher_checks'],[])
    def test_reorder_and_limit(self):
        self.create_check()
        for i in range(9):self.client.post(self.editor,dict(self.data,prompt='Question '+str(i)))
        self.assertEqual(self.assessment.questions.count(),10)
        self.assertContains(self.client.post(self.editor,self.data),'ten questions')
        self.client.post(self.editor,{'action':'down','question_id':str(self.question.pk)})
        self.assertEqual(list(self.assessment.questions.all())[1].pk,self.question.pk)
