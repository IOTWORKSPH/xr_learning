from django.contrib import admin
from .models import Experience


@admin.register(Experience)
class ExperienceAdmin(admin.ModelAdmin):
    list_display = ("title", "educator", "trigger_type", "updated_at")
    list_filter = ("trigger_type",)
    search_fields = ("title", "explanation")
