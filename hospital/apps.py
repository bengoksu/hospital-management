from django.apps import AppConfig


class HospitalConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'hospital'

    def ready(self):
        # Doktor rolündeki her kullanıcı randevu sisteminde otomatik yer alsın.
        from . import signals  # noqa: F401
