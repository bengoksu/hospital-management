from django.contrib.auth import get_user_model
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Department, DoctorProfile


@receiver(post_save, sender=get_user_model())
def create_doctor_profile(sender, instance, **kwargs):
    """Doktor rolü verilen kullanıcı için randevu profilini otomatik oluşturur."""
    if instance.role != "doctor":
        return

    department, _ = Department.objects.get_or_create(
        name="Genel Poliklinik",
        defaults={"description": "Henüz poliklinik ataması yapılmamış doktorlar."},
    )
    DoctorProfile.objects.get_or_create(
        user=instance,
        defaults={
            "department": department,
            "specialization": "Genel Pratisyen",
        },
    )
