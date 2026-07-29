from django.contrib import admin
from .models import (
    Appointment, Department, DoctorProfile, MedicalRecord,
    Message, Notification, Prescription, PrescriptionItem,
)


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ("name",)


@admin.register(DoctorProfile)
class DoctorProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "department", "specialization")

    def formfield_for_foreignkey(self, db_field, request, **kwargs):
        if db_field.name == "user":
            kwargs["queryset"] = db_field.remote_field.model.objects.filter(
                role="doctor"
            )

        return super().formfield_for_foreignkey(
            db_field,
            request,
            **kwargs,
        )



@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = (
        "patient",
        "doctor",
        "get_department",
        "appointment_date",
        "appointment_time",
        "status",
    )

    list_filter = (
        "doctor__department",
        "status",
        "appointment_date",
    )

    search_fields = (
        "patient__username",
        "patient__first_name",
        "patient__last_name",
        "doctor__user__username",
        "doctor__user__first_name",
        "doctor__user__last_name",
    )

    def get_department(self, obj):
        return obj.doctor.department

    get_department.short_description = "Poliklinik"


admin.site.register(MedicalRecord)
admin.site.register(Prescription)
admin.site.register(PrescriptionItem)
admin.site.register(Message)
admin.site.register(Notification)
