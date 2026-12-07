from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Educator identity; staff access is controlled separately by Django permissions."""

    organization = models.CharField(max_length=200, blank=True)
    class Role(models.TextChoices):
        STUDENT = "student", "Student"
        TEACHER = "teacher", "Teacher"
        BOTH = "both", "Student & Teacher"

    role = models.CharField(max_length=10, choices=Role.choices, blank=True)


class PracticeProgress(models.Model):
    learner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="practice_progress")
    lesson_slug = models.SlugField(max_length=80)
    completed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["learner", "lesson_slug"], name="unique_learner_practice")]
        ordering = ["-completed_at"]
