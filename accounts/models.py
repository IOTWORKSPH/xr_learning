from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Educator identity; staff access is controlled separately by Django permissions."""

    organization = models.CharField(max_length=200, blank=True)
