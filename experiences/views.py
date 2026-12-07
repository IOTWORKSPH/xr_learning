from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from .forms import ExperienceForm
from .models import Experience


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
        lessons = lessons.filter(trigger_type=trigger)
    else:
        trigger = ""
    return render(request, "experiences/workspace.html", {
        "active_workspace": "teacher", "section": "lessons" if library else "overview",
        "experience_count": owned.count(), "qr_count": owned.filter(trigger_type="qr").count(),
        "image_count": owned.filter(trigger_type="image").count(),
        "page_obj": Paginator(lessons, 9 if library else 3).get_page(request.GET.get("page")),
        "query": query, "trigger": trigger,
    })


@teacher_required
def experience_editor(request, pk=None):
    lesson = get_object_or_404(Experience, pk=pk, educator=request.user) if pk else None
    form = ExperienceForm(request.POST if request.method == "POST" else None, instance=lesson)
    if request.method == "POST" and form.is_valid():
        experience = form.save(commit=False)
        experience.educator = request.user
        experience.save()
        messages.success(request, "Your experience draft has been saved.")
        return redirect("experience_edit", pk=experience.pk)
    return render(request, "experiences/editor.html", {
        "active_workspace": "teacher", "section": "lessons", "form": form, "lesson": lesson,
    })


@teacher_required
def guide(request):
    return render(request, "experiences/guide.html", {"active_workspace": "teacher", "section": "guide"})
