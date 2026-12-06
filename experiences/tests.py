from django.contrib.auth import get_user_model
from django.test import TestCase
from .models import Experience


class FoundationTests(TestCase):
    def test_home_and_admin_access(self):
        self.assertContains(self.client.get("/"), "XR Learning")
        self.assertRedirects(self.client.get("/admin/"), "/admin/login/?next=/admin/")

    def test_experience_belongs_to_educator(self):
        educator = get_user_model().objects.create_user(username="teacher", password="test-password-481")
        lesson = Experience.objects.create(educator=educator, title="Explore a motor")
        self.assertEqual(educator.experiences.get(), lesson)
        self.assertEqual(lesson.trigger_type, Experience.TriggerType.QR)
