from datetime import date

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from .forms import AppointmentForm, PatientProfileForm
from .models import Appointment


def _is_patient(user):
    return user.is_authenticated and user.role == "patient"


@login_required
def patient_dashboard(request):
    if not _is_patient(request.user):
        return redirect("accounts:dashboard_redirect")

    appointments = Appointment.objects.filter(
        patient=request.user
    ).order_by(
        "appointment_date",
        "appointment_time",
    )

    context = {
        "appointments": appointments,
    }

    return render(
        request,
        "hospital/patient_dashboard.html",
        context,
    )


@login_required
def create_appointment(request):
    if not _is_patient(request.user):
        return redirect("accounts:dashboard_redirect")

    form = AppointmentForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        appointment = form.save(commit=False)
        appointment.patient = request.user

        if appointment.appointment_date < date.today():
            form.add_error(
                "appointment_date",
                "Geçmiş bir tarih için randevu oluşturamazsınız.",
            )
        else:
            appointment.save()
            messages.success(request, "Randevunuz başarıyla oluşturuldu.")
            return redirect("hospital:patient_dashboard")

    return render(
        request,
        "hospital/appointment_form.html",
        {"form": form},
    )


@login_required
def appointment_detail(request, appointment_id):
    if not _is_patient(request.user):
        return redirect("accounts:dashboard_redirect")

    appointment = get_object_or_404(
        Appointment.objects.select_related(
            "doctor__user",
            "doctor__department",
        ),
        id=appointment_id,
        patient=request.user,
    )

    return render(
        request,
        "hospital/appointment_detail.html",
        {"appointment": appointment},
    )


@login_required
def patient_profile(request):
    if not _is_patient(request.user):
        return redirect("accounts:dashboard_redirect")

    form = PatientProfileForm(request.POST or None, instance=request.user)

    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Profil bilgileriniz güncellendi.")
        return redirect("hospital:patient_profile")

    return render(
        request,
        "hospital/patient_profile.html",
        {"form": form},
    )
