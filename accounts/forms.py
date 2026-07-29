from django.contrib.auth.forms import UserCreationForm#Bu, Django’nun hazır kullanıcı kayıt formudur.

from .models import CustomUser#CustomUser, projedeki kullanıcıların veritabanı modelidir.


class PatientRegistrationForm(UserCreationForm):#Bu satır yeni bir form sınıfı oluşturur.Bu formu sıfırdan kurma. Django’nun hazır kullanıcı oluşturma formunu temel al.
    class Meta:#meta bu formun ayar kutusudur
        model = CustomUser#Bu form, CustomUser modeline bağlı çalışacak.
        fields = (#Hasta kayıt formunda yalnızca bu alanları ve bu sırayla göster.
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

    def __init__(self, *args, **kwargs):#__init__, form oluşturulduğu anda çalışan özel fonksiyondur.forma gönderilen tüm ek bilgiler
        super().__init__(*args, **kwargs)#Önce Django’nun hazır UserCreationForm kurulumunu çalıştır.

        for field_name in ("first_name", "last_name", "email"):#kullanıcı kayıt formunda bunlar boş bırakılırsa form geçerli olmaz.
            self.fields[field_name].required = True

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = "patient"

        if commit:
            user.save()

        return user
