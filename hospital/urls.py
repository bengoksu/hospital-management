from django.urls import path

from . import views


app_name = "hospital"

urlpatterns = [
    path(
        "patient/dashboard/",
        views.patient_dashboard,
        name="patient_dashboard",
    ),
    path(
        "patient/appointments/new/",
        views.create_appointment,
        name="create_appointment",
    ),
    path(
        "patient/appointments/<int:appointment_id>/",
        views.appointment_detail,
        name="appointment_detail",
    ),
    path(
        "patient/profile/",
        views.patient_profile,
        name="patient_profile",
    ),
]
