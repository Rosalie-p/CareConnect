from django.contrib import admin

from patients.models import Patient

# Register your models here.
@admin.register(Patient)
class PatientAdmin(admin.ModelAdmin):
    list_display = ['first_name', 'last_name', 'date_of_birth', 'gender']
    list_filter = ['gender', 'created_at']
    search_fields = ['first_name', 'last_name', 'national_id']
