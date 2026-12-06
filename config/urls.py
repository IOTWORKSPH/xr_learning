from django.contrib import admin
from django.urls import include, path
from accounts import views
from .health import health

urlpatterns = [
    path("health/", health, name="health"),
    path("", views.HomeView.as_view(), name="home"),
    path("accounts/", include("allauth.urls")),
    path("welcome/", views.onboarding, name="onboarding"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("admin/", admin.site.urls),
]
