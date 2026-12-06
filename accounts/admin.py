from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User


@admin.register(User)
class EducatorAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("Learning profile", {"fields": ("organization", "role")}),)
