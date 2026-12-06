from allauth.account.views import SignupView
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from .forms import RoleForm


class HomeView(SignupView):
    template_name = "home.html"


@login_required
def onboarding(request):
    form = RoleForm(request.POST or None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("dashboard")
    return render(request, "accounts/onboarding.html", {"form": form})


@login_required
def dashboard(request):
    if not request.user.role:
        return redirect("onboarding")
    return render(request, "accounts/dashboard.html")
