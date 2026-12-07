from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from experiences.models import Experience
from .models import PracticeProgress
from .practice import LESSONS


class StudentWorkspaceTests(TestCase):
    def setUp(self):
        self.student = get_user_model().objects.create_user(username='learner', role='student')
        self.other = get_user_model().objects.create_user(username='other', role='both')
        self.teacher = get_user_model().objects.create_user(username='teacher', role='teacher')
        Experience.objects.create(educator=self.teacher, title='Private educator-only draft')
        self.client.force_login(self.student)

    def test_discovery_and_progress_are_real_and_private(self):
        PracticeProgress.objects.create(learner=self.other, lesson_slug='electric-motor')
        response = self.client.get(reverse('student_workspace'))
        self.assertEqual(response.context['completed_count'], 0)
        self.assertEqual(response.context['available_count'], 3)
        self.assertContains(response, 'student-theme')
        self.assertContains(response, 'Practice lesson')
        self.assertNotContains(response, 'Private educator-only draft')
        self.assertNotContains(response, 'Create experience')
        self.assertNotContains(response, 'id="workspace-select"')
        self.assertContains(self.client.get(reverse('student_learning')), 'A little learning. A lasting connection.')

    def test_checkpoint_records_only_correct_answers_and_is_idempotent(self):
        url = reverse('student_lesson', args=['electric-motor'])
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertFalse(PracticeProgress.objects.exists())
        response = self.client.post(url, {'answer': 'stator'})
        self.assertContains(response, 'Not quite yet.')
        self.assertFalse(PracticeProgress.objects.exists())
        response = self.client.post(url, {'answer': 'rotor'}, follow=True)
        self.assertContains(response, 'Completed')
        self.assertEqual(PracticeProgress.objects.filter(learner=self.student).count(), 1)
        self.client.post(url, {'answer': 'rotor'})
        self.assertEqual(PracticeProgress.objects.filter(learner=self.student).count(), 1)
        response = self.client.get(reverse('student_learning'))
        self.assertEqual(response.context['completed_count'], 1)
        self.assertEqual(response.context['progress_percent'], 33)
        self.assertContains(response, 'Inside an electric motor')
        self.assertNotContains(response, 'Meet the microscope')

    def test_bad_answers_and_unknown_lessons(self):
        for answer in ['', 'forged-choice']:
            response = self.client.post(reverse('student_lesson', args=['electric-motor']), {'answer': answer})
            self.assertTrue(response.context['form'].errors)
        self.assertFalse(PracticeProgress.objects.exists())
        self.assertEqual(self.client.get(reverse('student_lesson', args=['private-teacher-draft'])).status_code, 404)

    def test_student_routes_require_the_correct_role(self):
        routes = [reverse('student_workspace'), reverse('student_learning'), reverse('student_guide'), reverse('student_lesson', args=['electric-motor'])]
        self.client.force_login(self.teacher)
        for url in routes:
            self.assertEqual(self.client.get(url).status_code, 403)
        self.assertEqual(self.client.post(routes[-1], {'answer': 'rotor'}).status_code, 403)
        self.client.logout()
        for url in routes:
            self.assertEqual(self.client.get(url).status_code, 302)

    def test_all_completed_and_dual_role_switching(self):
        for slug in LESSONS:
            PracticeProgress.objects.create(learner=self.student, lesson_slug=slug)
        response = self.client.get(reverse('student_workspace'))
        self.assertEqual(response.context['progress_percent'], 100)
        self.assertIsNone(response.context['next_lesson'])
        self.assertContains(response, 'Revisit your discoveries')
        self.client.force_login(self.other)
        response = self.client.post(reverse('switch_workspace'), {'workspace': 'student'}, follow=True)
        self.assertContains(response, 'student-theme')
        self.assertContains(response, 'id="workspace-select"')
        self.assertContains(response, 'Learner guide')
        self.assertContains(self.client.get(reverse('student_guide')), 'Find your next')
        response = self.client.post(reverse('switch_workspace'), {'workspace': 'teacher'}, follow=True)
        self.assertContains(response, 'YOUR TEACHING STUDIO')
        self.assertNotContains(response, 'student-theme')
