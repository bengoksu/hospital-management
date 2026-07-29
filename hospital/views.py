from datetime import date

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import (
    AppointmentForm, CancellationForm, DoctorProfileForm, LeaveRequestForm,
    MedicalRecordForm, MessageForm, PatientProfileForm, PrescriptionItemFormSet,
    WorkScheduleForm,
)
from .models import Appointment, LeaveRequest, MedicalRecord, Message, Notification, Prescription, WorkSchedule


def _is_patient(user):
    """Kullanıcının hasta olup olmadığını kontrol eder."""
    return user.is_authenticated and user.role == "patient"


def _is_doctor(user):
    """Kullanıcının doktor olup olmadığını kontrol eder."""
    return user.is_authenticated and user.role == "doctor"


@login_required
def doctor_dashboard(request):
    """Doktorun kendi randevularını ve istatistiklerini gösterir."""

    if not _is_doctor(request.user):
        return redirect("accounts:dashboard_redirect")

    today = timezone.localdate()

    doctor_profile = getattr(
        request.user,
        "doctor_profile",
        None,
    )

    appointments = Appointment.objects.none()

    if doctor_profile:
        appointments = Appointment.objects.filter(
            doctor=doctor_profile,
        ).select_related(
            "patient",
        )

    upcoming_appointments = appointments.filter(
        appointment_date__gte=today,
    ).exclude(
        status="cancelled",
    ).order_by(
        "appointment_date",
        "appointment_time",
    )[:5]

    context = {
        "doctor_profile": doctor_profile,
        "today": today,
        "today_count": appointments.filter(
            appointment_date=today,
        ).count(),
        "pending_count": appointments.filter(
            status="pending",
        ).count(),
        "approved_count": appointments.filter(
            status="approved",
        ).count(),
        "completed_count": appointments.filter(
            status="completed",
        ).count(),
        "cancelled_count": appointments.filter(
            status="cancelled",
        ).count(),
        "upcoming_appointments": upcoming_appointments,
    }

    return render(
        request,
        "hospital/doctor_dashboard.html",
        context,
    )


@login_required
def doctor_appointment_detail(request, appointment_id):
    if not _is_doctor(request.user):
        return redirect("accounts:dashboard_redirect")
    doctor_profile = getattr(request.user, "doctor_profile", None)
    if not doctor_profile:
        messages.error(request, "Doktor profiliniz henüz tamamlanmamış.")
        return redirect("hospital:doctor_dashboard")
    appointment = get_object_or_404(
        Appointment.objects.select_related("patient", "doctor__department"),
        id=appointment_id, doctor=doctor_profile,
    )
    medical_record = MedicalRecord.objects.filter(appointment=appointment).first()
    prescription = Prescription.objects.filter(appointment=appointment).first()
    cancellation_form = CancellationForm()
    medical_form = MedicalRecordForm(
        instance=medical_record,
        initial={"complaint": appointment.note} if not medical_record else None,
    )
    prescription_formset = PrescriptionItemFormSet(
        instance=prescription or Prescription(), prefix="prescription",
    )
    if request.method == "POST":
        action = request.POST.get("action")
        if action == "approve":
            if appointment.status == "pending":
                appointment.status = "approved"
                appointment.cancellation_reason = ""
                appointment.save(update_fields=("status", "cancellation_reason"))
                Notification.objects.create(
                    user=appointment.patient, title="Randevunuz onaylandı",
                    body=f"{appointment.appointment_date:%d.%m.%Y} tarihli randevunuz onaylandı.",
                )
                messages.success(request, "Randevu onaylandı.")
            else:
                messages.error(request, "Yalnızca bekleyen randevular onaylanabilir.")
            return redirect("hospital:doctor_appointment_detail", appointment.id)
        if action == "cancel":
            cancellation_form = CancellationForm(request.POST)
            if cancellation_form.is_valid() and appointment.status in ("pending", "approved"):
                appointment.status = "cancelled"
                appointment.cancellation_reason = cancellation_form.get_reason()
                appointment.save(update_fields=("status", "cancellation_reason"))
                Notification.objects.create(
                    user=appointment.patient, title="Randevunuz iptal edildi",
                    body=appointment.cancellation_reason,
                )
                messages.success(request, "Randevu iptal edildi.")
                return redirect("hospital:doctor_appointment_detail", appointment.id)
        if action in ("save_medical_record", "complete"):
            medical_form = MedicalRecordForm(request.POST, instance=medical_record)
            if appointment.status == "cancelled":
                messages.error(request, "İptal edilmiş randevuya muayene kaydı eklenemez.")
            elif action == "complete" and appointment.status != "approved":
                messages.error(request, "Yalnızca onaylanmış randevu tamamlanabilir.")
            elif medical_form.is_valid():
                with transaction.atomic():
                    record = medical_form.save(commit=False)
                    record.appointment = appointment
                    record.doctor = doctor_profile
                    record.patient = appointment.patient
                    record.save()
                    if action == "complete":
                        appointment.status = "completed"
                        appointment.save(update_fields=("status",))
                messages.success(request, "Muayene kaydı güncellendi.")
                return redirect("hospital:doctor_appointment_detail", appointment.id)
        if action == "save_prescription":
            if appointment.status not in ("approved", "completed"):
                messages.error(request, "Reçete yalnızca onaylanan veya tamamlanan randevuya yazılabilir.")
            else:
                prescription_instance = prescription or Prescription(
                    appointment=appointment, doctor=doctor_profile, patient=appointment.patient,
                )
                prescription_formset = PrescriptionItemFormSet(
                    request.POST, instance=prescription_instance, prefix="prescription",
                )
                if prescription_formset.is_valid():
                    with transaction.atomic():
                        prescription_instance.save()
                        prescription_formset.save()
                        Notification.objects.create(
                            user=appointment.patient,
                            title="Yeni reçeteniz hazır",
                            body=f"Dr. {doctor_profile} tarafından reçeteniz oluşturuldu.",
                        )
                    messages.success(request, "Reçete kaydedildi.")
                    return redirect("hospital:doctor_appointment_detail", appointment.id)
    previous_records = MedicalRecord.objects.filter(patient=appointment.patient).exclude(
        appointment=appointment
    ).select_related("appointment", "doctor__user").order_by("-created_at")[:5]
    return render(request, "hospital/doctor_appointment_detail.html", {
        "appointment": appointment, "doctor_profile": doctor_profile,
        "medical_record": medical_record, "medical_form": medical_form,
        "prescription": prescription, "prescription_formset": prescription_formset,
        "cancellation_form": cancellation_form, "previous_records": previous_records,
    })


def _doctor_profile_or_redirect(request):
    profile = getattr(request.user, "doctor_profile", None)
    if not profile:
        messages.error(request, "Bu işlem için doktor profiliniz tamamlanmalıdır.")
    return profile


@login_required
def doctor_schedule(request):
    if not _is_doctor(request.user):
        return redirect("accounts:dashboard_redirect")
    profile = _doctor_profile_or_redirect(request)
    if not profile:
        return redirect("hospital:doctor_dashboard")
    form = WorkScheduleForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        schedule = form.save(commit=False)
        schedule.doctor = profile
        schedule.save()
        messages.success(request, "Çalışma saati eklendi.")
        return redirect("hospital:doctor_schedule")
    return render(request, "hospital/doctor_schedule.html", {"form": form, "schedules": profile.work_schedules.all(), "doctor_profile": profile})


@login_required
def delete_doctor_schedule(request, schedule_id):
    if request.method == "POST" and _is_doctor(request.user):
        profile = _doctor_profile_or_redirect(request)
        get_object_or_404(WorkSchedule, id=schedule_id, doctor=profile).delete()
        messages.success(request, "Çalışma saati kaldırıldı.")
    return redirect("hospital:doctor_schedule")


@login_required
def doctor_leave_requests(request):
    if not _is_doctor(request.user):
        return redirect("accounts:dashboard_redirect")
    profile = _doctor_profile_or_redirect(request)
    if not profile:
        return redirect("hospital:doctor_dashboard")
    form = LeaveRequestForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        leave = form.save(commit=False)
        leave.doctor = profile
        leave.save()
        messages.success(request, "İzin talebiniz yönetici onayına gönderildi.")
        return redirect("hospital:doctor_leave_requests")
    return render(request, "hospital/doctor_leave_requests.html", {"form": form, "leave_requests": profile.leave_requests.all(), "doctor_profile": profile})


@login_required
def messages_inbox(request):
    if request.user.role not in ("doctor", "patient", "secretary"):
        return redirect("accounts:dashboard_redirect")
    form = MessageForm(request.POST or None, sender=request.user)
    if request.method == "POST" and form.is_valid():
        item = form.save(commit=False)
        item.sender = request.user
        item.save()
        Notification.objects.create(user=item.recipient, title=f"Yeni mesaj: {item.subject}", body=f"Gönderen: {request.user}")
        messages.success(request, "Mesajınız gönderildi.")
        return redirect("hospital:messages")
    received = Message.objects.filter(recipient=request.user).select_related("sender")
    sent = Message.objects.filter(sender=request.user).select_related("recipient")
    received.filter(is_read=False).update(is_read=True)
    template = "hospital/messages.html" if _is_doctor(request.user) else "hospital/patient_messages.html"
    return render(request, template, {"form": form, "received_messages": received, "sent_messages": sent, "doctor_profile": getattr(request.user, "doctor_profile", None)})


@login_required
def doctor_profile(request):
    if not _is_doctor(request.user):
        return redirect("accounts:dashboard_redirect")
    form = DoctorProfileForm(request.POST or None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Profil bilgileriniz güncellendi.")
        return redirect("hospital:doctor_profile")
    return render(request, "hospital/doctor_profile.html", {"form": form, "doctor_profile": getattr(request.user, "doctor_profile", None)})


@login_required
def notifications(request):
    items = Notification.objects.filter(user=request.user)
    items.filter(is_read=False).update(is_read=True)
    template = "hospital/notifications.html" if _is_doctor(request.user) else "hospital/patient_notifications.html"
    return render(request, template, {"notifications": items, "doctor_profile": getattr(request.user, "doctor_profile", None)})


@login_required
def patient_dashboard(request):
    """Hastanın kendi randevularını listeler."""

    if not _is_patient(request.user):
        return redirect("accounts:dashboard_redirect")

    appointments = Appointment.objects.filter(
        patient=request.user,
    ).select_related(
        "doctor__user",
        "doctor__department",
    ).order_by(
        "appointment_date",
        "appointment_time",
    )
    active_prescriptions = Prescription.objects.filter(
        patient=request.user,
        appointment__status__in=("approved", "completed"),
    ).select_related(
        "doctor__user",
        "doctor__department",
        "appointment",
    ).prefetch_related(
        "items",
    ).order_by("-updated_at")

    context = {
        "appointments": appointments,
        "active_prescriptions": active_prescriptions,
    }

    return render(
        request,
        "hospital/patient_dashboard.html",
        context,
    )


@login_required
def create_appointment(request):
    """Hastanın yeni randevu oluşturmasını sağlar."""

    if not _is_patient(request.user):
        return redirect("accounts:dashboard_redirect")

    form = AppointmentForm(
        request.POST or None,
    )

    if request.method == "POST" and form.is_valid():
        appointment = form.save(
            commit=False,
        )

        appointment.patient = request.user

        if appointment.appointment_date < date.today():
            form.add_error(
                "appointment_date",
                "Geçmiş bir tarih için randevu oluşturamazsınız.",
            )
        else:
            appointment.save()

            messages.success(
                request,
                "Randevunuz başarıyla oluşturuldu.",
            )

            return redirect(
                "hospital:patient_dashboard",
            )

    context = {
        "form": form,
    }

    return render(
        request,
        "hospital/appointment_form.html",
        context,
    )


@login_required
def appointment_detail(request, appointment_id):
    """Hastanın seçtiği randevunun detaylarını gösterir."""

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

    context = {
        "appointment": appointment,
    }

    return render(
        request,
        "hospital/appointment_detail.html",
        context,
    )


@login_required
def patient_profile(request):
    """Hastanın profil bilgilerini görüntülemesini ve güncellemesini sağlar."""

    if not _is_patient(request.user):
        return redirect("accounts:dashboard_redirect")

    form = PatientProfileForm(
        request.POST or None,
        instance=request.user,
    )

    if request.method == "POST" and form.is_valid():
        form.save()

        messages.success(
            request,
            "Profil bilgileriniz güncellendi.",
        )

        return redirect(
            "hospital:patient_profile",
        )

    context = {
        "form": form,
    }

    return render(
        request,
        "hospital/patient_profile.html",
        context,
    )
