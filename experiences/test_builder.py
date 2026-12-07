from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Experience
from .starters import CIRCUIT_BREAKER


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

    def test_circuit_breaker_starter_prefills_without_saving(self):
        response = self.client.get(reverse('experience_create'), {'starter': 'circuit-breaker'})
        self.assertEqual(response.context['form']['title'].value(), CIRCUIT_BREAKER['title'])
        self.assertEqual(response.context['form']['trigger_type'].value(), 'both')
        self.assertContains(response, 'Both QR code and image')
        self.assertFalse(Experience.objects.exists())
        response = self.client.post(reverse('experience_create'), dict(CIRCUIT_BREAKER, action='finish'))
        lesson = Experience.objects.get()
        self.assertEqual(lesson.trigger_type, 'both')
        self.assertEqual(lesson.educator, self.teacher)
        self.assertRedirects(response, reverse('experience_preview', args=[lesson.pk]))

    def test_starter_cannot_replace_an_existing_draft_or_posted_values(self):
        lesson = Experience.objects.create(educator=self.teacher, title='My existing lesson')
        response = self.client.get(reverse('experience_edit', args=[lesson.pk]), {'starter': 'circuit-breaker'})
        self.assertEqual(response.context['form']['title'].value(), 'My existing lesson')
        response = self.client.post(reverse('experience_create') + '?starter=circuit-breaker', {'title': '', 'trigger_type': 'both'})
        self.assertTrue(response.context['form'].errors.get('title'))
        self.assertEqual(Experience.objects.count(), 1)

    def test_both_access_counts_and_filters_include_the_lesson_once(self):
        lesson = Experience.objects.create(educator=self.teacher, **CIRCUIT_BREAKER)
        response = self.client.get(reverse('teacher_workspace'))
        self.assertEqual(response.context['experience_count'], 1)
        self.assertEqual(response.context['qr_count'], 1)
        self.assertEqual(response.context['image_count'], 1)
        for trigger in ['qr', 'image', 'both']:
            response = self.client.get(reverse('teacher_experiences'), {'trigger': trigger})
            self.assertEqual(list(response.context['page_obj']), [lesson])
