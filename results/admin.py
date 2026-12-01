from django.contrib import admin

from .models import LabResult


@admin.register(LabResult)
class LabResultAdmin(admin.ModelAdmin):
    list_display = ('referral', 'summary', 'uploaded_by', 'released_to_patient', 'created_at')
    list_filter = ('released_to_patient',)
