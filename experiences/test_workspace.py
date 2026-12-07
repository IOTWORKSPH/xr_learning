from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Experience


class WorkspaceTests(TestCase):
    def setUp(self):
        self.teacher = get_user_model().objects.create_user(username='teacher', role='teacher', email='teacher@example.com')
        self.student = get_user_model().objects.create_user(username='student', role='student')
        self.both = get_user_model().objects.create_user(username='both', role='both')
        self.owned = Experience.objects.create(educator=self.teacher, title='Electric motor', explanation='Explore the rotor.')
        self.other = Experience.objects.create(educator=self.both, title='Private lesson from another teacher', trigger_type='image')

    def test_dual_role_switching_and_session_persistence(self):
        self.client.force_login(self.both)
        response = self.client.get(reverse('dashboard'), follow=True)
        self.assertContains(response, 'id="workspace-select"')
        self.assertContains(response, 'YOUR TEACHING STUDIO')
        response = self.client.post(reverse('switch_workspace'), {'workspace': 'student'}, follow=True)
        self.assertContains(response, 'YOUR STUDENT WORKSPACE')
        self.assertNotContains(response, 'YOUR TEACHING STUDIO')
        self.assertContains(self.client.get(reverse('dashboard'), follow=True), 'YOUR STUDENT WORKSPACE')
        response = self.client.post(reverse('switch_workspace'), {'workspace': 'teacher'}, follow=True)
        self.assertContains(response, 'YOUR TEACHING STUDIO')
        self.assertEqual(self.client.get(reverse('switch_workspace')).status_code, 405)
        self.assertEqual(self.client.post(reverse('switch_workspace'), {'workspace': 'admin'}).status_code, 400)

    def test_single_roles_cannot_switch_or_access_other_workspace(self):
        for user, expected, forbidden in [(self.teacher, 'teacher_workspace', 'student_workspace'), (self.student, 'student_workspace', 'teacher_workspace')]:
            self.client.force_login(user)
            response = self.client.get(reverse('dashboard'), follow=True)
            self.assertNotContains(response, 'id="workspace-select"')
            self.assertEqual(response.resolver_match.url_name, expected)
            self.assertEqual(self.client.get(reverse(forbidden)).status_code, 403)
            self.assertEqual(self.client.post(reverse('switch_workspace'), {'workspace': 'teacher'}).status_code, 403)

    def test_teacher_counts_and_library_are_private(self):
        self.client.force_login(self.teacher)
        response = self.client.get(reverse('teacher_workspace'))
        self.assertEqual(response.context['experience_count'], 1)
        self.assertEqual(response.context['image_count'], 0)
        self.assertContains(response, self.owned.title)
        self.assertNotContains(response, self.other.title)
        response = self.client.get(reverse('teacher_experiences'), {'q': 'rotor'})
        self.assertContains(response, self.owned.title)
        response = self.client.get(reverse('teacher_experiences'), {'trigger': 'image'})
        self.assertContains(response, 'No matching experiences')

    def test_draft_create_edit_and_ownership(self):
        self.client.force_login(self.teacher)
        response = self.client.post(reverse('experience_create'), {'title': 'Inside a leaf', 'trigger_type': 'image', 'explanation': 'Find the veins.'})
        lesson = Experience.objects.get(title='Inside a leaf')
        self.assertEqual(lesson.educator, self.teacher)
        self.assertRedirects(response, reverse('experience_edit', args=[lesson.pk]))
        response = self.client.post(reverse('experience_edit', args=[lesson.pk]), {'title': 'Updated lesson', 'trigger_type': 'qr', 'explanation': '<script>alert(1)</script>'})
        self.assertEqual(response.status_code, 302)
        self.assertContains(self.client.get(reverse('teacher_experiences')), '&lt;script&gt;')
        self.assertEqual(self.client.get(reverse('experience_edit', args=[self.other.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse('experience_edit', args=[self.other.pk]), {'title': 'Stolen', 'trigger_type': 'qr'}).status_code, 404)
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(reverse('experience_create')).status_code, 403)
        self.assertEqual(self.client.post(reverse('experience_create'), {'title': 'No', 'trigger_type': 'qr'}).status_code, 403)

    def test_invalid_drafts_and_anonymous_access(self):
        self.assertEqual(self.client.get(reverse('teacher_workspace')).status_code, 302)
        self.client.force_login(self.teacher)
        for data in [{'title': '', 'trigger_type': 'qr'}, {'title': 'Bad trigger', 'trigger_type': 'object'}]:
            response = self.client.post(reverse('experience_create'), data)
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.context['form'].errors)
        self.assertEqual(Experience.objects.count(), 2)

    def test_role_change_clears_previous_workspace(self):
        self.client.force_login(self.both)
        self.client.post(reverse('switch_workspace'), {'workspace': 'student'})
        self.client.post(reverse('onboarding'), {'role': 'teacher'})
        self.assertContains(self.client.get(reverse('dashboard'), follow=True), 'YOUR TEACHING STUDIO')
        self.assertNotContains(self.client.get(reverse('teacher_workspace')), 'id="workspace-select"')

    def test_editor_guide_and_empty_views_render(self):
        self.client.force_login(self.teacher)
        self.assertContains(self.client.get(reverse('experience_create')), 'Save draft')
        self.assertContains(self.client.get(reverse('teacher_guide')), 'From curiosity to clarity')
        self.client.force_login(self.both)
        self.other.delete()
        self.assertContains(self.client.get(reverse('teacher_workspace')), 'Your first experience starts here')
