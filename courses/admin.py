from django.contrib import admin
from .models import Course, Enrollment, Certificate


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ("title", "price", "duration_weeks", "is_active")
    list_filter = ("is_active",)
    search_fields = ("title",)


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ("candidate", "course", "enrollment_type", "payment_status", "progress_percent", "is_completed", "enrolled_at")
    list_filter = ("enrollment_type", "payment_status", "is_completed")
    search_fields = ("candidate__username", "course__title")


@admin.register(Certificate)
class CertificateAdmin(admin.ModelAdmin):
    list_display = ("enrollment", "issued_at")
