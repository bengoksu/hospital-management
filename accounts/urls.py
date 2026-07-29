from django.contrib.auth import views as auth_views#djangonun hazır giriş çıkış sistemini alıyoruz.
from django.urls import path

from . import views#aynı klasördeki views.py dosyasını al.


app_name = "accounts"


urlpatterns = [
    path(
        "register/",
        views.patient_register,
        name="register",
    ),
    path(
        "login/",
        auth_views.LoginView.as_view(
            template_name="accounts/login.html",
        ),
        name="login",
    ),

    path(
        "logout/",
        auth_views.LogoutView.as_view(),
        name="logout",
    ),

    path(
        "dashboard/",
        views.dashboard_redirect,
        name="dashboard_redirect",
    ),
]
