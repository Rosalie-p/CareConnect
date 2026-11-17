from django.contrib import admin

from patients.models import Patient
from referrals.models import Referral

# Register your models here.
@admin.register(Referral)
class ReferralAdmin(admin.ModelAdmin):
	list_display = ('patient', 'service', 'referring_facility', 'receiving_facility', 'status', 'urgency', 'created_at')
	list_filter = ('status', 'urgency', 'receiving_facility')
	search_fields = ('patient__first_name', 'patient__last_name')
