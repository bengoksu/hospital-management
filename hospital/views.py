from datetime import date  # Bugünün tarihini almak için kullanılır.

from django.contrib import messages  # Kullanıcıya başarı veya hata mesajı göstermek için.
from django.contrib.auth.decorators import login_required  # Giriş kontrolü yapar.
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
# get_object_or_404: Kayıt bulur, bulamazsa 404 verir.
# redirect: Başka sayfaya gönderir.
# render: HTML dosyasını ekranda gösterir.

from .forms import (
    AppointmentForm,
    CancellationForm,
    MedicalRecordForm,
    PatientProfileForm,
    PrescriptionItemFormSet,
)
# Aynı uygulamadaki forms.py dosyasından formları alır.

from .models import Appointment, MedicalRecord, Prescription
# Aynı uygulamadaki models.py dosyasından Appointment modelini alır.


def _is_patient(user):
    # Kullanıcı giriş yapmış mı ve rolü patient mı kontrol eder.
    return user.is_authenticated and user.role == "patient"


def _is_doctor(user):
    return user.is_authenticated and user.role == "doctor"


@login_required
def doctor_dashboard(request):
    if not _is_doctor(request.user):
        return redirect("accounts:dashboard_redirect")

    today = timezone.localdate()
    doctor_profile = getattr(request.user, "doctor_profile", None)

    appointments = Appointment.objects.none()
    if doctor_profile:
        appointments = Appointment.objects.filter(
            doctor=doctor_profile,
        ).select_related("patient")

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
        "today_count": appointments.filter(appointment_date=today).count(),
        "pending_count": appointments.filter(status="pending").count(),
        "approved_count": appointments.filter(status="approved").count(),
        "completed_count": appointments.filter(status="completed").count(),
        "cancelled_count": appointments.filter(status="cancelled").count(),
        "upcoming_appointments": upcoming_appointments,
    }

    return render(request, "hospital/doctor_dashboard.html", context)


@login_required
def doctor_appointment_detail(request, appointment_id):
    if not _is_doctor(request.user):
        return redirect("accounts:dashboard_redirect")

    doctor_profile = getattr(request.user, "doctor_profile", None)
    if not doctor_profile:
        messages.error(request, "Doktor profiliniz henüz tamamlanmamış.")
        return redirect("hospital:doctor_dashboard")

    appointment = get_object_or_404(
        Appointment.objects.select_related(
            "patient",
            "doctor__department",
        ),
        id=appointment_id,
        doctor=doctor_profile,
    )
    medical_record = MedicalRecord.objects.filter(
        appointment=appointment,
    ).first()
    prescription = Prescription.objects.filter(
        appointment=appointment,
    ).first()
    cancellation_form = CancellationForm()
    medical_form = MedicalRecordForm(
        instance=medical_record,
        initial={"complaint": appointment.note} if not medical_record else None,
    )
    prescription_formset = PrescriptionItemFormSet(
        instance=prescription or Prescription(),
        prefix="prescription",
    )

    if request.method == "POST":
        action = request.POST.get("action")

        if action == "approve":
            if appointment.status != "pending":
                messages.error(request, "Yalnızca bekleyen randevular onaylanabilir.")
            else:
                appointment.status = "approved"
                appointment.cancellation_reason = ""
                appointment.save(update_fields=["status", "cancellation_reason"])
                messages.success(request, "Randevu onaylandı.")
            return redirect("hospital:doctor_appointment_detail", appointment.id)

        if action == "cancel":
            cancellation_form = CancellationForm(request.POST)
            if cancellation_form.is_valid():
                if appointment.status not in ("pending", "approved"):
                    messages.error(
                        request,
                        "Tamamlanan veya iptal edilen randevu değiştirilemez.",
                    )
                else:
                    appointment.status = "cancelled"
                    appointment.cancellation_reason = cancellation_form.get_reason()
                    appointment.save(
                        update_fields=["status", "cancellation_reason"],
                    )
                    messages.success(request, "Randevu iptal edildi.")
                    return redirect(
                        "hospital:doctor_appointment_detail",
                        appointment.id,
                    )

        if action in ("save_medical_record", "complete"):
            medical_form = MedicalRecordForm(
                request.POST,
                instance=medical_record,
            )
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
                        appointment.save(update_fields=["status"])
                messages.success(
                    request,
                    "Muayene tamamlandı." if action == "complete"
                    else "Muayene notları kaydedildi.",
                )
                return redirect(
                    "hospital:doctor_appointment_detail",
                    appointment.id,
                )

        if action == "save_prescription":
            if appointment.status not in ("approved", "completed"):
                messages.error(
                    request,
                    "Reçete yalnızca onaylanan veya tamamlanan muayeneye yazılabilir.",
                )
            else:
                prescription_instance = prescription or Prescription(
                    appointment=appointment,
                    doctor=doctor_profile,
                    patient=appointment.patient,
                )
                prescription_formset = PrescriptionItemFormSet(
                    request.POST,
                    instance=prescription_instance,
                    prefix="prescription",
                )
                if prescription_formset.is_valid():
                    with transaction.atomic():
                        prescription_instance.save()
                        prescription_formset.save()
                    messages.success(request, "Reçete kaydedildi.")
                    return redirect(
                        "hospital:doctor_appointment_detail",
                        appointment.id,
                    )

    previous_records = MedicalRecord.objects.filter(
        patient=appointment.patient,
    ).exclude(
        appointment=appointment,
    ).select_related(
        "appointment",
        "doctor__user",
    ).order_by("-created_at")[:5]

    context = {
        "appointment": appointment,
        "doctor_profile": doctor_profile,
        "medical_record": medical_record,
        "medical_form": medical_form,
        "prescription": prescription,
        "prescription_formset": prescription_formset,
        "cancellation_form": cancellation_form,
        "previous_records": previous_records,
    }
    return render(request, "hospital/doctor_appointment_detail.html", context)


@login_required
def patient_dashboard(request):
    # Sadece giriş yapan kullanıcı bu fonksiyona ulaşabilir.

    if not _is_patient(request.user):
        # Kullanıcı hasta değilse kendi paneline gönderilir.
        return redirect("accounts:dashboard_redirect")

    appointments = Appointment.objects.filter(
        patient=request.user
        # Sadece giriş yapan hastanın randevularını getirir.
    ).order_by(
        "appointment_date",
        "appointment_time",
        # Randevuları önce tarihe, sonra saate göre sıralar.
    )

    context = {
        "appointments": appointments,
        # Randevuları HTML dosyasına göndermek için hazırlanır.
    }

    return render(
        request,
        "hospital/patient_dashboard.html",
        context,
        # Hasta paneli HTML dosyasını randevularla birlikte açar.
    )


@login_required
def create_appointment(request):
    # Randevu oluşturma sayfasını yönetir.

    if not _is_patient(request.user):
        # Hasta olmayan kullanıcı randevu oluşturamaz.
        return redirect("accounts:dashboard_redirect")

    form = AppointmentForm(request.POST or None)
    # Sayfa ilk açıldıysa boş form oluşturur.
    # Form gönderildiyse gelen bilgileri forma aktarır.

    if request.method == "POST" and form.is_valid():
        # Form gönderildiyse ve bilgiler geçerliyse çalışır.

        appointment = form.save(commit=False)
        # Randevu nesnesini oluşturur ama henüz veritabanına kaydetmez.

        appointment.patient = request.user
        # Randevunun hastasını giriş yapan kullanıcı yapar.

        if appointment.appointment_date < date.today():
            # Seçilen tarih bugünden önceyse hata verir.

            form.add_error(
                "appointment_date",
                "Geçmiş bir tarih için randevu oluşturamazsınız.",
                # Hata mesajını tarih alanının altında gösterir.
            )
        else:
            appointment.save()
            # Randevuyu veritabanına kaydeder.

            messages.success(request, "Randevunuz başarıyla oluşturuldu.")
            # Kullanıcıya başarı mesajı hazırlar.

            return redirect("hospital:patient_dashboard")
            # Kayıttan sonra hasta paneline gönderir.

    return render(
        request,
        "hospital/appointment_form.html",
        {"form": form},
        # Randevu formunu HTML sayfasında gösterir.
    )


@login_required
def appointment_detail(request, appointment_id):
    # Seçilen tek bir randevunun detayını gösterir.

    if not _is_patient(request.user):
        # Hasta olmayan kullanıcı bu sayfaya giremez.
        return redirect("accounts:dashboard_redirect")

    appointment = get_object_or_404(
        Appointment.objects.select_related(
            "doctor__user",
            # Doktorun kullanıcı bilgilerini de getirir.

            "doctor__department",
            # Doktorun bölüm bilgisini de getirir.
            "medical_record",
            "prescription",
        ).prefetch_related(
            "prescription__items",
        ),
        id=appointment_id,
        # URL'den gelen randevu numarasına göre arar.

        patient=request.user,
        # Randevunun giriş yapan hastaya ait olmasını şart koşar.
    )

    return render(
        request,
        "hospital/appointment_detail.html",
        {"appointment": appointment},
        # Bulunan randevuyu detay HTML sayfasına gönderir.
    )


@login_required
def patient_profile(request):
    # Hastanın profil bilgilerini görüntüleme ve güncelleme işlemini yapar.

    if not _is_patient(request.user):
        # Hasta olmayan kullanıcı bu sayfaya giremez.
        return redirect("accounts:dashboard_redirect")

    form = PatientProfileForm(request.POST or None, instance=request.user)
    # Formu giriş yapan kullanıcının mevcut bilgileriyle doldurur.
    # Form gönderildiyse yeni bilgileri de alır.

    if request.method == "POST" and form.is_valid():
        # Profil formu gönderilmiş ve geçerliyse çalışır.

        form.save()
        # Değiştirilen profil bilgilerini veritabanına kaydeder.

        messages.success(request, "Profil bilgileriniz güncellendi.")
        # Kullanıcıya başarı mesajı gösterir.

        return redirect("hospital:patient_profile")
        # Güncellemeden sonra tekrar profil sayfasına gönderir.

    return render(
        request,
        "hospital/patient_profile.html",
        {"form": form},
        # Profil formunu HTML sayfasında gösterir.
    )
