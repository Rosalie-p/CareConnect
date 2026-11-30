from django.contrib import admin

from referrals.models import Referral, ReferralStatusHistory


@admin.register(Referral)
class ReferralAdmin(admin.ModelAdmin):
    list_display = ('patient', 'service', 'referring_facility', 'receiving_facility', 'status', 'urgency', 'created_at')
    list_filter = ('status', 'urgency', 'receiving_facility')
    search_fields = ('patient__first_name', 'patient__last_name')


@admin.register(ReferralStatusHistory)
class ReferralStatusHistoryAdmin(admin.ModelAdmin):
    list_display = ('referral', 'from_status', 'to_status', 'changed_by', 'changed_at')
    list_filter = ('to_status',)