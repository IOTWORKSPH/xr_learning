from django.contrib import admin
from django.urls import include, path
from accounts import views
from accounts import student_views
from .health import health
from experiences import views as experience_views
from experiences import media_views
from experiences import hotspots
from experiences import knowledge
from experiences import sharing
from experiences import space

urlpatterns = [
    path("space/", space.workspace, name="place_in_space"),
    path("space/items/<uuid:pk>/model.glb", space.item_file, name="space_item_file"),
    path("space/items/<uuid:pk>/remove/", space.remove_item, name="space_remove"),
    path("space/prepare/", space.prepare_scene, name="space_prepare"),
    path("space/scenes/<uuid:pk>/model.glb", space.scene_file, name="space_scene_file"),
    path("health/", health, name="health"),
    path("", views.HomeView.as_view(), name="home"),
    path("accounts/", include("allauth.urls")),
    path("welcome/", views.onboarding, name="onboarding"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("dashboard/switch/", views.switch_workspace, name="switch_workspace"),
    path("dashboard/student/", student_views.workspace, name="student_workspace"),
    path("dashboard/student/learning/", student_views.workspace, {"library": True}, name="student_learning"),
    path("dashboard/student/practice/<slug:slug>/", student_views.lesson, name="student_lesson"),
    path("dashboard/student/guide/", student_views.guide, name="student_guide"),
    path("dashboard/teacher/", experience_views.workspace, name="teacher_workspace"),
    path("dashboard/teacher/experiences/", experience_views.workspace, {"library": True}, name="teacher_experiences"),
    path("dashboard/teacher/experiences/new/", experience_views.experience_editor, name="experience_create"),
    path("dashboard/teacher/experiences/<uuid:pk>/", experience_views.experience_editor, name="experience_edit"),
    path("dashboard/teacher/experiences/<uuid:pk>/preview/", experience_views.experience_preview, name="experience_preview"),
    path("dashboard/teacher/experiences/<uuid:pk>/materials/", media_views.studio, name="experience_assets"),
    path("dashboard/teacher/experiences/<uuid:pk>/hotspots/", hotspots.editor, name="experience_hotspots"),
    path("dashboard/teacher/experiences/<uuid:pk>/knowledge-check/", knowledge.editor, name="knowledge_editor"),
    path("learn/<uuid:pk>/check/", knowledge.learner, name="knowledge_check"),
    path("dashboard/teacher/experiences/<uuid:pk>/publish/", media_views.publish, name="experience_publish"),
    path("dashboard/teacher/experiences/<uuid:pk>/remove/<uuid:asset_id>/", media_views.remove_asset, name="experience_remove_asset"),
    path("dashboard/teacher/experiences/<uuid:pk>/qr/", media_views.qr_code, name="experience_qr"),
    path("learning-assets/<uuid:asset_id>/", media_views.asset_file, name="experience_asset_file"),
    path("ar-assets/<uuid:asset_id>/model.glb", media_views.native_ar_model, name="native_ar_model"),
    path("learn/<uuid:pk>/ar-source/", media_views.refresh_ar_source, name="refresh_ar_source"),
    path("learn/<uuid:pk>/", media_views.learner, name="learner_experience"),
    path("dashboard/teacher/experiences/<uuid:pk>/share/", sharing.studio, name="experience_sharing"),
    path("embed/<uuid:pk>/", sharing.embedded_preview, name="embedded_experience"),
    path("share/<uuid:pk>/", media_views.shared_preview, name="shared_experience"),
    path("share/<uuid:pk>/cover/", media_views.shared_cover, name="shared_experience_cover"),
    path("learn/<uuid:pk>/scan/", media_views.learner, {'scan': True}, name="learner_image_ar"),
    path("dashboard/teacher/guide/", experience_views.guide, name="teacher_guide"),
    path("admin/", admin.site.urls),
]
