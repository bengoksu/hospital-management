from django.urls import path

from . import views


app_name = "hospital"

urlpatterns = [
    path(
        "doctor/dashboard/",
        views.doctor_dashboard,
        name="doctor_dashboard",
    ),
    path("doctor/appointments/<int:appointment_id>/", views.doctor_appointment_detail, name="doctor_appointment_detail"),
    path("doctor/schedule/", views.doctor_schedule, name="doctor_schedule"),
    path("doctor/schedule/<int:schedule_id>/delete/", views.delete_doctor_schedule, name="delete_doctor_schedule"),
    path("doctor/leave-requests/", views.doctor_leave_requests, name="doctor_leave_requests"),
    path("doctor/profile/", views.doctor_profile, name="doctor_profile"),
    path("messages/", views.messages_inbox, name="messages"),
    path("notifications/", views.notifications, name="notifications"),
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
