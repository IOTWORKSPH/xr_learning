from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Experience


class GuidedBuilderTests(TestCase):
    def setUp(self):
        self.teacher = get_user_model().objects.create_user(username='teacher', role='teacher')
        self.other = get_user_model().objects.create_user(username='other', role='both')
        self.client.force_login(self.teacher)

    def test_finish_saves_the_learning_story_and_opens_private_preview(self):
        response = self.client.post(reverse('experience_create'), {
            'title': 'A new discovery', 'learning_goal': 'Name the main parts.',
            'explanation': 'Look closely.\nThink about how the parts fit together.',
            'reflection_question': 'What did you notice?', 'trigger_type': 'qr', 'action': 'finish',
        })
        lesson = Experience.objects.get(title='A new discovery')
        self.assertRedirects(response, reverse('experience_preview', args=[lesson.pk]))
        self.assertEqual(lesson.learning_goal, 'Name the main parts.')
        self.assertEqual(lesson.reflection_question, 'What did you notice?')
        preview = self.client.get(response.url)
        self.assertContains(preview, 'Only you can see this preview.')
        self.assertContains(preview, 'What did you notice?')
        self.assertContains(preview, 'Look closely.<br>')

    def test_save_exit_allows_a_minimal_draft(self):
        response = self.client.post(reverse('experience_create'), {'title': 'An idea for later', 'trigger_type': 'image', 'action': 'save_exit'})
        self.assertRedirects(response, reverse('teacher_experiences'))
        self.assertEqual(Experience.objects.get().educator, self.teacher)

    def test_validation_returns_to_the_step_that_needs_attention(self):
        response = self.client.post(reverse('experience_create'), {'title': '', 'trigger_type': 'qr'})
        self.assertEqual(response.context['initial_step'], 1)
        response = self.client.post(reverse('experience_create'), {'title': 'Valid title', 'trigger_type': 'qr', 'explanation': 'x' * 10001})
        self.assertEqual(response.context['initial_step'], 2)
        self.assertTrue(response.context['form'].errors.get('explanation'))
        self.assertContains(response, 'Let’s make a small correction.')
        self.assertFalse(Experience.objects.exists())

    def test_preview_escapes_content_and_enforces_ownership(self):
        lesson = Experience.objects.create(educator=self.teacher, title='<script>title</script>', learning_goal='<script>goal</script>', explanation='<script>story</script>', reflection_question='<script>question</script>')
        url = reverse('experience_preview', args=[lesson.pk])
        response = self.client.get(url)
        self.assertNotContains(response, '<script>story</script>')
        self.assertContains(response, '&lt;script&gt;story&lt;/script&gt;')
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(url).status_code, 404)
        self.other.role = 'student'
        self.other.save()
        self.assertEqual(self.client.get(url).status_code, 403)

    def test_edit_preserves_legacy_object_plan(self):
        lesson = Experience.objects.create(educator=self.teacher, title='Legacy draft', trigger_type='object')
        response = self.client.post(reverse('experience_edit', args=[lesson.pk]), {'title': 'Legacy updated', 'trigger_type': 'object', 'learning_goal': 'Look carefully.'})
        self.assertEqual(response.status_code, 302)
        lesson.refresh_from_db()
        self.assertEqual(lesson.trigger_type, 'object')
