# Django'nun hazır form yapısını kullanabilmek için forms modülünü alıyoruz.
from django import forms

# Kullanıcı modelimizi kullanmak için içe aktarıyoruz.
from accounts.models import CustomUser

# Formların bağlı olacağı modelleri içe aktarıyoruz.
from .models import (
    Appointment, MedicalRecord, Prescription,
    PrescriptionItem,
)


# Randevu oluşturmak için kullanılan form.
# ModelForm olduğu için Appointment modeline bağlı çalışır.
class AppointmentForm(forms.ModelForm):
    class Meta:
        # Bu formun bağlı olduğu model.
        model = Appointment

        # Formda kullanıcıya gösterilecek alanlar.
        fields = (
            "doctor",
            "appointment_date",
            "appointment_time",
            "note",
        )

        # Alanların kullanıcıya görünen Türkçe isimleri.
        labels = {
            "doctor": "Doktor",
            "appointment_date": "Randevu tarihi",
            "appointment_time": "Randevu saati",
            "note": "Notunuz",
        }

        # Alanların HTML'de nasıl görüneceğini belirler.
        widgets = {
            # Tarih seçme kutusu oluşturur.
            "appointment_date": forms.DateInput(attrs={"type": "date"}),

            # Saat seçme kutusu oluşturur.
            "appointment_time": forms.TimeInput(attrs={"type": "time"}),

            # Not alanını çok satırlı metin kutusu yapar.
            "note": forms.Textarea(
                attrs={
                    "rows": 4,
                    "placeholder": "Doktorunuza iletmek istediğiniz not (isteğe bağlı)",
                }
            ),
        }

    # Formdaki doktor, tarih ve saat alanlarını birlikte kontrol eder.
    def clean(self):
        # Önce Django'nun hazır kontrollerini çalıştırır.
        cleaned = super().clean()

        # Kontrolden geçmiş form verilerini alır.
        doctor = cleaned.get("doctor")
        appointment_date = cleaned.get("appointment_date")
        appointment_time = cleaned.get("appointment_time")

        # Doktor, tarih ve saat doluysa çakışma kontrolü yapar.
        if doctor and appointment_date and appointment_time:
            # Aynı doktora aynı tarih ve saatte daha önce randevu alınmış mı?
            if Appointment.objects.filter(
                doctor=doctor,
                appointment_date=appointment_date,
                appointment_time=appointment_time,
            ).exists():
                # Aynı saat doluysa formu geçersiz yapar.
                raise forms.ValidationError("Bu doktorun seçtiğiniz tarih ve saatte başka bir randevusu var.")

        # Kontrol edilmiş verileri geri döndürür.
        return cleaned


# Hastanın profil bilgilerini düzenlemek için kullanılan form.
class PatientProfileForm(forms.ModelForm):
    class Meta:
        # Bu form CustomUser modeline bağlıdır.
        model = CustomUser

        # Hasta yalnızca ad, soyad ve e-posta alanlarını değiştirebilir.
        fields = ("first_name", "last_name", "email")

        # Alanların kullanıcıya görünen isimleri.
        labels = {
            "first_name": "Ad",
            "last_name": "Soyad",
            "email": "E-posta adresi",
        }

        widgets = {
            # E-posta alanını HTML'de email türünde input yapar.
            "email": forms.EmailInput(),
        }


# Doktor profil formu, PatientProfileForm'dan miras alır.
# Şu anda hasta profil formuyla aynı alanları kullanır.
class DoctorProfileForm(PatientProfileForm):
    # Yeni bir özellik eklenmediği için pass yazılmıştır.
    pass


# Randevu iptal sebebini almak için kullanılan normal form.
# Bir modele doğrudan bağlı olmadığı için forms.Form kullanılmıştır.
class CancellationForm(forms.Form):
    # Kullanıcının hazır iptal sebeplerinden birini seçmesini sağlar.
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

    # Kullanıcı "Diğer" seçerse kendi açıklamasını yazabilir.
    custom_reason = forms.CharField(
        label="Açıklama",

        # Her zaman zorunlu değildir.
        required=False,

        # Alanı üç satırlık metin kutusu yapar.
        widget=forms.Textarea(attrs={"rows": 3}),
    )

    # İptal sebebi ve açıklama alanını birlikte kontrol eder.
    def clean(self):
        # Django'nun hazır form kontrollerini çalıştırır.
        cleaned_data = super().clean()

        # Kullanıcı "Diğer" seçtiyse ama açıklama yazmadıysa hata verir.
        if (
            cleaned_data.get("cancellation_reason") == "other"
            and not cleaned_data.get("custom_reason", "").strip()
        ):
            # Hatayı doğrudan custom_reason alanına ekler.
            self.add_error("custom_reason", "Lütfen iptal sebebini yazın.")

        return cleaned_data

    # Gerçek iptal sebebini döndüren yardımcı metot.
    def get_reason(self):
        # "Diğer" seçildiyse kullanıcının yazdığı açıklamayı döndürür.
        if self.cleaned_data["cancellation_reason"] == "other":
            return self.cleaned_data["custom_reason"].strip()

        # Hazır seçeneklerden biri seçildiyse seçilen değeri döndürür.
        return self.cleaned_data["cancellation_reason"]



# Doktorun hastaya ait muayene kaydını oluşturması için kullanılan form.
class MedicalRecordForm(forms.ModelForm):
    class Meta:
        # Bu form MedicalRecord modeline bağlıdır.
        model = MedicalRecord

        # Formda gösterilecek muayene alanları.
        fields = ("complaint", "examination_result", "diagnosis", "treatment", "doctor_note", "follow_up_date")

        # Alanların kullanıcıya görünen Türkçe isimleri.
        labels = {
            "complaint": "Hastanın şikâyeti", "examination_result": "Muayene sonucu",
            "diagnosis": "Tanı", "treatment": "Tedavi ve öneriler",
            "doctor_note": "Doktor notu", "follow_up_date": "Kontrol tarihi",
        }

        # Form alanlarının HTML görünümünü belirler.
        widgets = {
            # Metin alanlarını üç satırlık textarea yapar.
            "complaint": forms.Textarea(attrs={"rows": 3}),
            "examination_result": forms.Textarea(attrs={"rows": 3}),
            "diagnosis": forms.Textarea(attrs={"rows": 3}),
            "treatment": forms.Textarea(attrs={"rows": 3}),
            "doctor_note": forms.Textarea(attrs={"rows": 3}),

            # Kontrol tarihini takvimden seçilebilir yapar.
            "follow_up_date": forms.DateInput(attrs={"type": "date"}),
        }


# Bir reçeteye birden fazla ilaç eklemek için formset oluşturur.
# Prescription ana model, PrescriptionItem ise reçetedeki ilaç modelidir.
PrescriptionItemFormSet = forms.inlineformset_factory(
    Prescription, PrescriptionItem,

    # Her ilaç için gösterilecek alanlar.
    fields=("medicine_name", "dosage", "frequency", "duration", "description"),

    # Alanların kullanıcıya görünen isimleri.
    labels={"medicine_name": "İlaç adı", "dosage": "Doz", "frequency": "Kullanım sıklığı", "duration": "Kullanım süresi", "description": "Açıklama"},

    # Açıklama alanını iki satırlık metin kutusu yapar.
    widgets={"description": forms.Textarea(attrs={"rows": 2})},

    # Form açıldığında bir tane boş ilaç formu gösterir.
    extra=1,

    # Eklenen ilaçların silinebilmesini sağlar.
    can_delete=True,
)
