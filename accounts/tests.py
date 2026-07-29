from datetime import time, timedelta

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from hospital.models import Appointment, Department, DoctorProfile

from .models import CustomUser


class DoctorDashboardTests(TestCase):
    def setUp(self):
        self.doctor_user = CustomUser.objects.create_user(
            username="doctor",
            password="test-password",
            role="doctor",
            first_name="Ayşe",
            last_name="Yılmaz",
        )
        self.patient = CustomUser.objects.create_user(
            username="patient",
            password="test-password",
            role="patient",
        )
        department = Department.objects.create(name="Kardiyoloji")
        self.doctor = self.doctor_user.doctor_profile
        self.doctor.department = department
        self.doctor.specialization = "Kardiyoloji Uzmanı"
        self.doctor.save(update_fields=("department", "specialization"))

    def test_doctor_is_redirected_to_doctor_dashboard(self):
        self.client.force_login(self.doctor_user)

        response = self.client.get(reverse("accounts:dashboard_redirect"))

        self.assertRedirects(response, reverse("hospital:doctor_dashboard"))

    def test_dashboard_shows_only_logged_in_doctors_appointments(self):
        today = timezone.localdate()
        Appointment.objects.create(
            patient=self.patient,
            doctor=self.doctor,
            appointment_date=today,
            appointment_time=time(10, 0),
            status="pending",
        )
        Appointment.objects.create(
            patient=self.patient,
            doctor=self.doctor,
            appointment_date=today + timedelta(days=1),
            appointment_time=time(11, 0),
            status="approved",
        )
        self.client.force_login(self.doctor_user)

        response = self.client.get(reverse("hospital:doctor_dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["today_count"], 1)
        self.assertEqual(response.context["pending_count"], 1)
        self.assertEqual(response.context["approved_count"], 1)
        self.assertEqual(len(response.context["upcoming_appointments"]), 2)

    def test_patient_cannot_open_doctor_dashboard(self):
        self.client.force_login(self.patient)

        response = self.client.get(reverse("hospital:doctor_dashboard"))

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse("accounts:dashboard_redirect"))
