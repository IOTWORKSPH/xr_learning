from allauth.account.views import SignupView
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect, render
from django.http import HttpResponseBadRequest
from django.views.decorators.http import require_POST
from .forms import RoleForm


class HomeView(SignupView):
    template_name = "home.html"


@login_required
def onboarding(request):
    if request.method == "GET" and request.user.role and request.GET.get("edit") != "1":
        return redirect("dashboard")
    form = RoleForm(request.POST or None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        request.session.pop("active_workspace", None)
        return redirect("dashboard")
    return render(request, "accounts/onboarding.html", {"form": form})


@login_required
def dashboard(request):
    if not request.user.role:
        return redirect("onboarding")
    workspace = request.user.role
    if workspace == "both":
        workspace = request.session.get("active_workspace", "teacher")
    if workspace not in {"teacher", "student"}:
        workspace = "teacher"
    return redirect(f"{workspace}_workspace")


@login_required
@require_POST
def switch_workspace(request):
    if request.user.role != "both":
        raise PermissionDenied("Workspace switching is available to dual-role accounts.")
    workspace = request.POST.get("workspace")
    if workspace not in {"teacher", "student"}:
        return HttpResponseBadRequest("Choose a valid workspace.")
    request.session["active_workspace"] = workspace
    return redirect("dashboard")


@login_required
def student_workspace(request):
    if request.user.role not in {"student", "both"}:
        raise PermissionDenied("A student profile is required.")
    request.session["active_workspace"] = "student"
    return render(request, "accounts/student_workspace.html", {"active_workspace": "student", "section": "overview"})
