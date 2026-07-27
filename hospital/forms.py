from django import forms

from accounts.models import CustomUser

from .models import Appointment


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
