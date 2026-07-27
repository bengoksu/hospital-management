from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from .forms import PatientRegistrationForm


def patient_register(request):
    if request.user.is_authenticated:
        return redirect("accounts:dashboard_redirect")

    form = PatientRegistrationForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(
            request,
            "Hesabınız oluşturuldu. Şimdi giriş yapabilirsiniz.",
        )
        return redirect("accounts:login")

    return render(
        request,
        "accounts/register.html",
        {"form": form},
    )


@login_required
def dashboard_redirect(request):
    if request.user.role == "patient":
        return redirect("hospital:patient_dashboard")

    if request.user.role == "admin":
        return redirect("/admin/")

    return redirect("hospital:patient_dashboard")
