from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Q, Prefetch
from django.shortcuts import get_object_or_404, redirect, render

from .forms import ExperienceForm
from .models import Experience, ExperienceAsset
from .starters import CIRCUIT_BREAKER
from .assets import asset_state


def teacher_required(view):
    @login_required
    @wraps(view)
    def guarded(request, *args, **kwargs):
        if not request.user.role:
            return redirect("onboarding")
        if request.user.role not in {"teacher", "both"}:
            raise PermissionDenied("A teacher profile is required.")
        request.session["active_workspace"] = "teacher"
        return view(request, *args, **kwargs)
    return guarded


@teacher_required
def workspace(request, library=False):
    owned = Experience.objects.filter(educator=request.user)
    query = request.GET.get("q", "").strip()[:200]
    trigger = request.GET.get("trigger", "")
    lessons = owned
    if query:
        lessons = lessons.filter(Q(title__icontains=query) | Q(explanation__icontains=query))
    if trigger in Experience.TriggerType.values:
        lessons = lessons.filter(trigger_type__in=[trigger, "both"] if trigger in {"qr", "image"} else [trigger])
    else:
        trigger = ""
    lessons=lessons.prefetch_related(Prefetch('assets',queryset=ExperienceAsset.objects.filter(active=True,kind__in=['model','photo']).order_by('-created_at'),to_attr='cover_assets'))
    page=Paginator(lessons, 9 if library else 3).get_page(request.GET.get('page'))
    for lesson in page:
        lesson.cover_model=next((asset for asset in lesson.cover_assets if asset.kind=='model'),None)
        lesson.cover_photo=next((asset for asset in lesson.cover_assets if asset.kind=='photo'),None)
    return render(request, "experiences/workspace.html", {
        "active_workspace": "teacher", "section": "lessons" if library else "overview",
        "experience_count": owned.count(), "qr_count": owned.filter(trigger_type__in=["qr", "both"]).count(),
        "image_count": owned.filter(trigger_type__in=["image", "both"]).count(),
        "page_obj": page,
        "query": query, "trigger": trigger,
    })


@teacher_required
def experience_editor(request, pk=None):
    lesson = get_object_or_404(Experience, pk=pk, educator=request.user) if pk else None
    initial = CIRCUIT_BREAKER if lesson is None and request.method == "GET" and request.GET.get("starter") == "circuit-breaker" else None
    form = ExperienceForm(request.POST if request.method == "POST" else None, instance=lesson, initial=initial)
    if request.method == "POST" and form.is_valid():
        experience = form.save(commit=False)
        experience.educator = request.user
        experience.is_published = False
        experience.published_at = None
        experience.save()
        messages.success(request, "Your experience draft has been saved.")
        if request.POST.get("action") == "save_exit":
            return redirect("teacher_experiences")
        if request.POST.get("action") == "finish":
            return redirect("experience_preview", pk=experience.pk)
        return redirect("experience_edit", pk=experience.pk)
    return render(request, "experiences/editor.html", {
        "active_workspace": "teacher", "section": "lessons", "form": form, "lesson": lesson,
        "initial_step": 1 if form.errors.get("title") or form.errors.get("learning_goal") else 2 if form.errors.get("explanation") or form.errors.get("reflection_question") else 3 if form.errors.get("trigger_type") else 1,
        "starter_examples": {
            "motor": {"title": "Inside an electric motor", "learning_goal": "Identify the rotor and stator, and describe which part moves.", "explanation": "An electric motor turns electrical energy into movement. The stator stays in place, while the rotor turns inside it. Look for the shaft connected to the rotor and think about how it transfers movement.", "reflection_question": "Which part turns: the rotor or the stator?"},
            "leaf": {"title": "A closer look at a leaf", "learning_goal": "Recognize the veins of a leaf and describe their role.", "explanation": "A leaf has a network of veins that carries water and other materials. Look at the central vein and the smaller veins branching from it. Compare the pattern with a leaf you can find nearby.", "reflection_question": "What do you notice about the pattern of the veins?"},
            "tool": {"title": "Get to know a classroom tool", "learning_goal": "Name the main parts of the tool and explain what each part does.", "explanation": "Start by looking at the whole tool. Name its main parts, then explain how each part contributes to its purpose. Add an example of where a learner might encounter it.", "reflection_question": "Which part would you explain first to someone seeing this tool for the first time?"},
        },
    })


@teacher_required
def experience_preview(request, pk):
    lesson = get_object_or_404(Experience, pk=pk, educator=request.user)
    return render(request, "experiences/preview.html", dict(asset_state(lesson), **{
        "active_workspace": "teacher", "section": "lessons", "lesson": lesson,
    }))


@teacher_required
def guide(request):
    return render(request, "experiences/guide.html", {"active_workspace": "teacher", "section": "guide"})
