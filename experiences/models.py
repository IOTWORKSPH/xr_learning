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
    is_published = models.BooleanField(default=False, db_default=False)
    published_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


def asset_path(instance, filename):
    suffix = filename.rsplit('.', 1)[-1].lower()
    return f"experiences/{instance.experience_id}/{uuid.uuid4().hex}.{suffix}"


class ExperienceAsset(models.Model):
    class Kind(models.TextChoices):
        PHOTO = "photo", "Reference photo"
        MODEL = "model", "3D model"
        TARGET = "target", "Image tracking data"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    experience = models.ForeignKey(Experience, on_delete=models.CASCADE, related_name="assets")
    kind = models.CharField(max_length=10, choices=Kind.choices)
    file = models.FileField(upload_to=asset_path)
    label = models.CharField(max_length=150, blank=True)
    illustrative = models.BooleanField(default=False)
    active = models.BooleanField(default=True)
    source_photo = models.ForeignKey('self', null=True, blank=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']


class ModelHotspot(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    model = models.ForeignKey(ExperienceAsset, on_delete=models.CASCADE, related_name='hotspots')
    label = models.CharField(max_length=80)
    explanation = models.TextField(max_length=1500)
    position = models.JSONField()
    normal = models.JSONField()
    resource_url = models.URLField(max_length=1000, blank=True)
    resource_label = models.CharField(max_length=80, blank=True)
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order', 'created_at', 'id']


class KnowledgeCheck(models.Model):
    experience = models.OneToOneField(Experience, on_delete=models.CASCADE, related_name='knowledge_check')
    enabled = models.BooleanField(default=False)
    revision = models.UUIDField(default=uuid.uuid4, editable=False)
    updated_at = models.DateTimeField(auto_now=True)


class CheckQuestion(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    assessment = models.ForeignKey(KnowledgeCheck, on_delete=models.CASCADE, related_name='questions')
    prompt = models.CharField(max_length=300)
    choices = models.JSONField()
    correct_choice = models.PositiveSmallIntegerField()
    explanation = models.TextField(max_length=1000, blank=True)
    hint = models.CharField(max_length=300, blank=True)
    order = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['order', 'created_at', 'id']


class KnowledgeAttempt(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    assessment = models.ForeignKey(KnowledgeCheck, on_delete=models.CASCADE, related_name='attempts')
    learner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='knowledge_attempts')
    revision = models.UUIDField()
    score = models.PositiveSmallIntegerField()
    total = models.PositiveSmallIntegerField()
    answers = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)


def space_file_path(instance, filename):
    return f"spaces/{instance.owner_id}/{uuid.uuid4().hex}.glb"


class SpaceItem(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='space_items')
    title = models.CharField(max_length=150)
    file = models.FileField(upload_to=space_file_path)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']


class SpaceScene(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    file = models.FileField(upload_to=space_file_path)
    sources = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)
