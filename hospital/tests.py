from datetime import time

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import CustomUser

from .models import (
    Appointment,
    Department,
    DoctorProfile,
    MedicalRecord,
    Prescription,
    PrescriptionItem,
)


class DoctorAppointmentWorkflowTests(TestCase):
    def setUp(self):
        department = Department.objects.create(name="Dahiliye")
        self.doctor_user = CustomUser.objects.create_user(
            username="doctor-workflow",
            password="test-password",
            role="doctor",
        )
        self.other_doctor_user = CustomUser.objects.create_user(
            username="other-doctor",
            password="test-password",
            role="doctor",
        )
        self.patient = CustomUser.objects.create_user(
            username="workflow-patient",
            password="test-password",
            role="patient",
            email="patient@example.com",
        )
        self.doctor = self.doctor_user.doctor_profile
        self.doctor.department = department
        self.doctor.save(update_fields=["department"])
        self.other_doctor = self.other_doctor_user.doctor_profile
        self.other_doctor.department = department
        self.other_doctor.save(update_fields=["department"])
        self.appointment = Appointment.objects.create(
            patient=self.patient,
            doctor=self.doctor,
            appointment_date=timezone.localdate(),
            appointment_time=time(9, 30),
            note="Baş ağrısı",
        )
        self.detail_url = reverse(
            "hospital:doctor_appointment_detail",
            args=[self.appointment.id],
        )

    def test_doctor_can_approve_pending_appointment(self):
        self.client.force_login(self.doctor_user)

        response = self.client.post(self.detail_url, {"action": "approve"})

        self.assertRedirects(response, self.detail_url)
        self.appointment.refresh_from_db()
        self.assertEqual(self.appointment.status, "approved")

    def test_doctor_can_cancel_with_reason(self):
        self.client.force_login(self.doctor_user)

        response = self.client.post(
            self.detail_url,
            {
                "action": "cancel",
                "cancellation_reason": "Doktor izinli",
                "custom_reason": "",
            },
        )

        self.assertRedirects(response, self.detail_url)
        self.appointment.refresh_from_db()
        self.assertEqual(self.appointment.status, "cancelled")
        self.assertEqual(self.appointment.cancellation_reason, "Doktor izinli")

    def test_approved_appointment_can_be_completed_with_medical_record(self):
        self.appointment.status = "approved"
        self.appointment.save(update_fields=["status"])
        self.client.force_login(self.doctor_user)

        response = self.client.post(
            self.detail_url,
            {
                "action": "complete",
                "complaint": "Baş ağrısı",
                "examination_result": "Genel durum iyi",
                "diagnosis": "Migren",
                "treatment": "Dinlenme",
                "doctor_note": "Özel klinik not",
                "follow_up_date": "",
            },
        )

        self.assertRedirects(response, self.detail_url)
        self.appointment.refresh_from_db()
        self.assertEqual(self.appointment.status, "completed")
        record = MedicalRecord.objects.get(appointment=self.appointment)
        self.assertEqual(record.doctor, self.doctor)
        self.assertEqual(record.patient, self.patient)

    def test_other_doctor_cannot_open_appointment(self):
        self.client.force_login(self.other_doctor_user)

        response = self.client.get(self.detail_url)

        self.assertEqual(response.status_code, 404)

    def test_doctor_can_create_prescription_with_multiple_items(self):
        self.appointment.status = "approved"
        self.appointment.save(update_fields=["status"])
        self.client.force_login(self.doctor_user)

        response = self.client.post(
            self.detail_url,
            {
                "action": "save_prescription",
                "prescription-TOTAL_FORMS": "2",
                "prescription-INITIAL_FORMS": "0",
                "prescription-MIN_NUM_FORMS": "0",
                "prescription-MAX_NUM_FORMS": "1000",
                "prescription-0-medicine_name": "İlaç A",
                "prescription-0-dosage": "500 mg",
                "prescription-0-frequency": "Günde 2 kez",
                "prescription-0-duration": "5 gün",
                "prescription-0-description": "Tok karnına",
                "prescription-1-medicine_name": "İlaç B",
                "prescription-1-dosage": "10 mg",
                "prescription-1-frequency": "Günde 1 kez",
                "prescription-1-duration": "3 gün",
                "prescription-1-description": "",
            },
        )

        self.assertRedirects(response, self.detail_url)
        prescription = Prescription.objects.get(appointment=self.appointment)
        self.assertEqual(PrescriptionItem.objects.filter(prescription=prescription).count(), 2)
        self.client.force_login(self.patient)
        dashboard = self.client.get(reverse("hospital:patient_dashboard"))
        self.assertContains(dashboard, "Aktif Reçetelerim")
        self.assertContains(dashboard, "İlaç A")
        self.assertContains(dashboard, "Günde 2 kez")

    def test_patient_sees_cancellation_reason_but_not_private_doctor_note(self):
        self.appointment.status = "cancelled"
        self.appointment.cancellation_reason = "Acil durum oluştu"
        self.appointment.save(update_fields=["status", "cancellation_reason"])
        MedicalRecord.objects.create(
            appointment=self.appointment,
            doctor=self.doctor,
            patient=self.patient,
            diagnosis="Migren",
            doctor_note="Hastaya gösterilmemeli",
        )
        self.client.force_login(self.patient)

        response = self.client.get(
            reverse("hospital:appointment_detail", args=[self.appointment.id]),
        )

        self.assertContains(response, "Acil durum oluştu")
        self.assertNotContains(response, "Hastaya gösterilmemeli")


class AutomaticDoctorProfileTests(TestCase):
    def test_new_doctor_is_immediately_available_for_appointments(self):
        doctor_user = CustomUser.objects.create_user(
            username="new-auto-doctor",
            password="test-password",
            role="doctor",
        )

        profile = DoctorProfile.objects.get(user=doctor_user)

        self.assertEqual(profile.department.name, "Genel Poliklinik")
        self.assertTrue(
            Appointment._meta.get_field("doctor").remote_field.model.objects.filter(
                user=doctor_user,
            ).exists()
        )

# Create your tests here.
