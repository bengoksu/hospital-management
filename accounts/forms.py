from django.contrib.auth.forms import UserCreationForm

from .models import CustomUser


class PatientRegistrationForm(UserCreationForm):
    class Meta:
        model = CustomUser
        fields = (
            "first_name",
            "last_name",
            "username",
            "email",
            "password1",
            "password2",
        )
        labels = {
            "first_name": "Ad",
            "last_name": "Soyad",
            "username": "Kullanıcı adı",
            "email": "E-posta",
            "password1": "Şifre",
            "password2": "Şifre tekrar",
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for field_name in ("first_name", "last_name", "email"):
            self.fields[field_name].required = True

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = "patient"

        if commit:
            user.save()

        return user
