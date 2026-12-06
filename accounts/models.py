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
