from django.contrib import admin
from .models import (
    Appointment, Department, DoctorProfile, LeaveRequest, MedicalRecord,
    Message, Notification, Prescription, PrescriptionItem, WorkSchedule,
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


@admin.register(LeaveRequest)
class LeaveRequestAdmin(admin.ModelAdmin):
    list_display = ("doctor", "start_date", "end_date", "status", "created_at")
    list_filter = ("status", "start_date")
    search_fields = ("doctor__user__username", "doctor__user__first_name", "doctor__user__last_name", "reason")
    list_editable = ("status",)

    def save_model(self, request, obj, form, change):
        old_status = None
        if change:
            old_status = LeaveRequest.objects.filter(pk=obj.pk).values_list("status", flat=True).first()
        super().save_model(request, obj, form, change)
        if old_status and old_status != obj.status:
            Notification.objects.create(
                user=obj.doctor.user,
                title=f"İzin talebiniz {obj.get_status_display().lower()}",
                body=obj.admin_note or f"{obj.start_date:%d.%m.%Y} - {obj.end_date:%d.%m.%Y}",
            )


admin.site.register(WorkSchedule)
admin.site.register(MedicalRecord)
admin.site.register(Prescription)
admin.site.register(PrescriptionItem)
admin.site.register(Message)
admin.site.register(Notification)
