from django.contrib import admin
from django.urls import include, path
from accounts import views
from .health import health
from experiences import views as experience_views

urlpatterns = [
    path("health/", health, name="health"),
    path("", views.HomeView.as_view(), name="home"),
    path("accounts/", include("allauth.urls")),
    path("welcome/", views.onboarding, name="onboarding"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("dashboard/switch/", views.switch_workspace, name="switch_workspace"),
    path("dashboard/student/", views.student_workspace, name="student_workspace"),
    path("dashboard/teacher/", experience_views.workspace, name="teacher_workspace"),
    path("dashboard/teacher/experiences/", experience_views.workspace, {"library": True}, name="teacher_experiences"),
    path("dashboard/teacher/experiences/new/", experience_views.experience_editor, name="experience_create"),
    path("dashboard/teacher/experiences/<uuid:pk>/", experience_views.experience_editor, name="experience_edit"),
    path("dashboard/teacher/guide/", experience_views.guide, name="teacher_guide"),
    path("admin/", admin.site.urls),
]
