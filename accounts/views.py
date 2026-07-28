from django.contrib import messages
from django.contrib.auth.decorators import login_required#bir view'e sadece giriş yapmış kullanıcılar girebilir.
from django.shortcuts import redirect, render
from .forms import PatientRegistrationForm


def patient_register(request):
    if request.user.is_authenticated:#Django, gelen isteği hangi kullanıcının gönderdiğini request.user içinde tutar.#is_authenticated nedir?Bu kullanıcı sisteme giriş yapmış mı?
        return redirect("accounts:dashboard_redirect")#app_name = "accounts" kısmındnan geliyor.returnyölendirir ve fonksiyonu o anda bitirir.

    form = PatientRegistrationForm(request.POST or None)#Sayfa ilk açıldıysa → boş form oluşturur.Kullanıcı butona bastıysa → doldurulmuş form oluşturur.

    if request.method == "POST" and form.is_valid():#Kullanıcı formu gönderdi mi?Form doğru doldurulmuş mu kontrol et.
        form.save()#Artık veritabanına kaydet.
        messages.success(
            request,
            "Hesabınız oluşturuldu. Şimdi giriş yapabilirsiniz.",
        )
        return redirect("accounts:login")#Zaten giriş yapmış bir kullanıcının tekrar kayıt sayfasına girmesi istenmiyor.

    return render(
        request,
        "accounts/register.html",
        {"form": form},#Oluşturduğum formu HTML sayfasına gönder.
    )


@login_required
def dashboard_redirect(request):
    if request.user.role == "patient":
        return redirect("hospital:patient_dashboard")

    if request.user.role == "doctor":
        return redirect("hospital:doctor_dashboard")

    if request.user.role == "admin":
        return redirect("/admin/")

    return redirect("hospital:patient_dashboard")
