from functools import wraps

from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.http import Http404
from django.shortcuts import redirect, render
from django.views.decorators.http import require_http_methods

from .models import PracticeProgress
from .practice import LESSONS
from experiences.models import Experience
from experiences.models import KnowledgeAttempt
from django.db.models import F, Max


def student_required(view):
    @login_required
    @wraps(view)
    def guarded(request, *args, **kwargs):
        if not request.user.role:
            return redirect("onboarding")
        if request.user.role not in {"student", "both"}:
            raise PermissionDenied("A student profile is required.")
        request.session["active_workspace"] = "student"
        return view(request, *args, **kwargs)
    return guarded


def learning_context(user):
    completed = set(user.practice_progress.filter(lesson_slug__in=LESSONS).values_list("lesson_slug", flat=True))
    lessons = [dict(lesson, completed=slug in completed) for slug, lesson in LESSONS.items()]
    return {
        "active_workspace": "student", "lessons": lessons,
        "completed_count": len(completed), "available_count": len(lessons),
        "progress_percent": round(len(completed) / len(lessons) * 100),
        "next_lesson": next((lesson for lesson in lessons if not lesson["completed"]), None),
    }


@student_required
def workspace(request, library=False):
    context = learning_context(request.user)
    context["section"] = "learning" if library else "overview"
    context["completed_lessons"] = [lesson for lesson in context["lessons"] if lesson["completed"]]
    published = Experience.objects.filter(is_published=True).select_related('educator').prefetch_related('assets').order_by('-published_at')[:12]
    context['published_lessons'] = [{'lesson': item, 'photo': next((asset for asset in item.assets.all() if asset.active and asset.kind == 'photo'), None)} for item in published]
    results=KnowledgeAttempt.objects.filter(learner=request.user,revision=F('assessment__revision'),assessment__enabled=True,assessment__experience__is_published=True).values('assessment__experience_id','assessment__experience__title','total').annotate(best=Max('score'),last_taken=Max('created_at')).order_by('-last_taken')[:12]
    context['teacher_checks']=[dict(lesson_id=row['assessment__experience_id'],title=row['assessment__experience__title'],best=row['best'],total=row['total'],percentage=round(row['best']/row['total']*100)) for row in results if row['total']]
    return render(request, "accounts/student_workspace.html", context)


class CheckpointForm(forms.Form):
    answer = forms.ChoiceField(widget=forms.RadioSelect, label="Choose your answer")

    def __init__(self, *args, lesson, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["answer"].choices = lesson["options"]


@student_required
@require_http_methods(["GET", "POST"])
def lesson(request, slug):
    content = LESSONS.get(slug)
    if content is None:
        raise Http404("Practice lesson not found.")
    form = CheckpointForm(request.POST if request.method == "POST" else None, lesson=content)
    feedback = None
    if request.method == "POST" and form.is_valid():
        if form.cleaned_data["answer"] == content["answer"]:
            PracticeProgress.objects.get_or_create(learner=request.user, lesson_slug=slug)
            messages.success(request, "Nice discovery! This practice lesson is now complete.")
            return redirect("student_lesson", slug=slug)
        feedback = content["hint"]
    context = learning_context(request.user)
    context.update(lesson=content, form=form, feedback=feedback, section="learning",
        is_complete=request.user.practice_progress.filter(lesson_slug=slug).exists())
    return render(request, "student/lesson.html", context)


@student_required
def guide(request):
    return render(request, "student/guide.html", {"active_workspace": "student", "section": "guide"})
