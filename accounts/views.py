from django.contrib.auth import authenticate, login,logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render


def role_dashboard_redirect(user):
    if user.role == "patient":
        return redirect("patient_dashboard")

    elif user.role == "doctor":
        return redirect("doctor_dashboard")

    elif user.role == "secretary":
        return redirect("secretary_dashboard")

    elif user.role == "admin":
        return redirect("admin_dashboard")

    return redirect("login")


def login_view(request):
    hata_mesaji = None

    if request.method == "POST":
        kullanici_adi = request.POST.get("username")
        sifre = request.POST.get("password")

        user = authenticate(
            request,
            username=kullanici_adi,
            password=sifre,
        )

        if user is not None:
            login(request, user)

            return role_dashboard_redirect(user)

        else:
            hata_mesaji = "Kullanıcı adı veya şifre hatalı."

    return render(
        request,
        "accounts/login.html",
        {"hata_mesaji": hata_mesaji},
    )


@login_required
def patient_dashboard(request):
    if request.user.role != "patient":
        return role_dashboard_redirect(request.user)

    return render(
        request,
        "accounts/patient_dashboard.html",
    )


@login_required
def doctor_dashboard(request):
    if request.user.role != "doctor":
        return role_dashboard_redirect(request.user)

    return render(
        request,
        "accounts/doctor_dashboard.html",
    )


@login_required
def secretary_dashboard(request):
    if request.user.role != "secretary":
        return role_dashboard_redirect(request.user)

    return render(
        request,
        "accounts/secretary_dashboard.html",
    )


@login_required
def admin_dashboard(request):
    if request.user.role != "admin":
        return role_dashboard_redirect(request.user)

    return render(
        request,
        "accounts/admin_dashboard.html",
    )
@login_required
def logout_view(request):
    logout(request)
    return redirect("login")