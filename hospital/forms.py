from django import forms

from accounts.models import CustomUser

from .models import (
    Appointment, LeaveRequest, MedicalRecord, Message, Prescription,
    PrescriptionItem, WorkSchedule,
)


class AppointmentForm(forms.ModelForm):
    class Meta:
        model = Appointment
        fields = (
            "doctor",
            "appointment_date",
            "appointment_time",
            "note",
        )
        labels = {
            "doctor": "Doktor",
            "appointment_date": "Randevu tarihi",
            "appointment_time": "Randevu saati",
            "note": "Notunuz",
        }
        widgets = {
            "appointment_date": forms.DateInput(attrs={"type": "date"}),
            "appointment_time": forms.TimeInput(attrs={"type": "time"}),
            "note": forms.Textarea(
                attrs={
                    "rows": 4,
                    "placeholder": "Doktorunuza iletmek istediğiniz not (isteğe bağlı)",
                }
            ),
        }

    def clean(self):
        cleaned = super().clean()
        doctor = cleaned.get("doctor")
        appointment_date = cleaned.get("appointment_date")
        appointment_time = cleaned.get("appointment_time")
        if doctor and appointment_date and appointment_time:
            if Appointment.objects.filter(
                doctor=doctor,
                appointment_date=appointment_date,
                appointment_time=appointment_time,
            ).exists():
                raise forms.ValidationError("Bu doktorun seçtiğiniz tarih ve saatte başka bir randevusu var.")
            schedules = WorkSchedule.objects.filter(
                doctor=doctor, weekday=appointment_date.weekday(), is_active=True,
            )
            if schedules.exists() and not schedules.filter(
                start_time__lte=appointment_time, end_time__gt=appointment_time,
            ).exists():
                self.add_error("appointment_time", "Seçtiğiniz saat doktorun çalışma takvimi dışında.")
            if LeaveRequest.objects.filter(
                doctor=doctor, status="approved",
                start_date__lte=appointment_date, end_date__gte=appointment_date,
            ).exists():
                self.add_error("appointment_date", "Doktor seçtiğiniz tarihte izinli.")
        return cleaned


class PatientProfileForm(forms.ModelForm):
    class Meta:
        model = CustomUser
        fields = ("first_name", "last_name", "email")
        labels = {
            "first_name": "Ad",
            "last_name": "Soyad",
            "email": "E-posta adresi",
        }
        widgets = {
            "email": forms.EmailInput(),
        }


class DoctorProfileForm(PatientProfileForm):
    pass


class CancellationForm(forms.Form):
    cancellation_reason = forms.ChoiceField(
        label="İptal sebebi",
        choices=(
            ("", "İptal sebebi seçin"),
            ("Doktor izinli", "Doktor izinli"),
            ("Saat uygun değil", "Saat uygun değil"),
            ("Acil durum oluştu", "Acil durum oluştu"),
            ("Yanlış randevu zamanı", "Yanlış randevu zamanı"),
            ("other", "Diğer"),
        ),
    )
    custom_reason = forms.CharField(
        label="Açıklama",
        required=False,
        widget=forms.Textarea(attrs={"rows": 3}),
    )

    def clean(self):
        cleaned_data = super().clean()
        if (
            cleaned_data.get("cancellation_reason") == "other"
            and not cleaned_data.get("custom_reason", "").strip()
        ):
            self.add_error("custom_reason", "Lütfen iptal sebebini yazın.")
        return cleaned_data

    def get_reason(self):
        if self.cleaned_data["cancellation_reason"] == "other":
            return self.cleaned_data["custom_reason"].strip()
        return self.cleaned_data["cancellation_reason"]



class MedicalRecordForm(forms.ModelForm):
    class Meta:
        model = MedicalRecord
        fields = ("complaint", "examination_result", "diagnosis", "treatment", "doctor_note", "follow_up_date")
        labels = {
            "complaint": "Hastanın şikâyeti", "examination_result": "Muayene sonucu",
            "diagnosis": "Tanı", "treatment": "Tedavi ve öneriler",
            "doctor_note": "Doktor notu", "follow_up_date": "Kontrol tarihi",
        }
        widgets = {
            "complaint": forms.Textarea(attrs={"rows": 3}),
            "examination_result": forms.Textarea(attrs={"rows": 3}),
            "diagnosis": forms.Textarea(attrs={"rows": 3}),
            "treatment": forms.Textarea(attrs={"rows": 3}),
            "doctor_note": forms.Textarea(attrs={"rows": 3}),
            "follow_up_date": forms.DateInput(attrs={"type": "date"}),
        }


PrescriptionItemFormSet = forms.inlineformset_factory(
    Prescription, PrescriptionItem,
    fields=("medicine_name", "dosage", "frequency", "duration", "description"),
    labels={"medicine_name": "İlaç adı", "dosage": "Doz", "frequency": "Kullanım sıklığı", "duration": "Kullanım süresi", "description": "Açıklama"},
    widgets={"description": forms.Textarea(attrs={"rows": 2})},
    extra=1, can_delete=True,
)


class WorkScheduleForm(forms.ModelForm):
    class Meta:
        model = WorkSchedule
        fields = ("weekday", "start_time", "end_time", "is_active")
        labels = {"weekday": "Gün", "start_time": "Başlangıç", "end_time": "Bitiş", "is_active": "Aktif"}
        widgets = {"start_time": forms.TimeInput(attrs={"type": "time"}), "end_time": forms.TimeInput(attrs={"type": "time"})}

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("start_time") and cleaned.get("end_time") and cleaned["start_time"] >= cleaned["end_time"]:
            self.add_error("end_time", "Bitiş saati başlangıç saatinden sonra olmalıdır.")
        return cleaned


class LeaveRequestForm(forms.ModelForm):
    class Meta:
        model = LeaveRequest
        fields = ("start_date", "end_date", "reason")
        labels = {"start_date": "Başlangıç tarihi", "end_date": "Bitiş tarihi", "reason": "İzin nedeni"}
        widgets = {"start_date": forms.DateInput(attrs={"type": "date"}), "end_date": forms.DateInput(attrs={"type": "date"}), "reason": forms.Textarea(attrs={"rows": 4})}

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("start_date") and cleaned.get("end_date") and cleaned["start_date"] > cleaned["end_date"]:
            self.add_error("end_date", "Bitiş tarihi başlangıç tarihinden önce olamaz.")
        return cleaned


class MessageForm(forms.ModelForm):
    class Meta:
        model = Message
        fields = ("recipient", "subject", "body")
        labels = {"recipient": "Alıcı", "subject": "Konu", "body": "Mesaj"}
        widgets = {"body": forms.Textarea(attrs={"rows": 4})}

    def __init__(self, *args, sender=None, **kwargs):
        super().__init__(*args, **kwargs)
        allowed_roles = ["doctor", "secretary"] if sender and sender.role == "patient" else ["patient", "doctor", "secretary"]
        self.fields["recipient"].queryset = CustomUser.objects.filter(role__in=allowed_roles).exclude(pk=getattr(sender, "pk", None))
