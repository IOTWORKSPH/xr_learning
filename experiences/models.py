import uuid
from django.conf import settings
from django.db import models


class Experience(models.Model):
    class TriggerType(models.TextChoices):
        QR = "qr", "QR code"
        IMAGE = "image", "Image target"
        BOTH = "both", "QR code + image"
        OBJECT = "object", "Object target (future)"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    educator = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="experiences")
    title = models.CharField(max_length=200)
    explanation = models.TextField(blank=True)
    learning_goal = models.CharField(max_length=300, blank=True)
    reflection_question = models.CharField(max_length=300, blank=True)
    trigger_type = models.CharField(max_length=10, choices=TriggerType.choices, default=TriggerType.QR)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title
