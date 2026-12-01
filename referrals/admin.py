from django.contrib import admin

from referrals.models import Referral, ReferralStatusHistory


@admin.register(Referral)
class ReferralAdmin(admin.ModelAdmin):
    list_display = ('patient', 'service', 'referring_facility', 'receiving_facility', 'status', 'urgency', 'created_at')
    list_filter = ('status', 'urgency', 'receiving_facility')
    search_fields = ('patient__first_name', 'patient__last_name')

    def save_model(self, request, obj, form, change):
        # Remember the old status so we can log the change
        old_status = Referral.objects.get(pk=obj.pk).status if change else None
        super().save_model(request, obj, form, change)
        if change and old_status != obj.status:
            ReferralStatusHistory.objects.create(
                referral=obj,
                from_status=old_status,
                to_status=obj.status,
                changed_by=request.user,
                note='Changed in admin',
            )


@admin.register(ReferralStatusHistory)
class ReferralStatusHistoryAdmin(admin.ModelAdmin):
    list_display = ('referral', 'from_status', 'to_status', 'changed_by', 'changed_at')
    list_filter = ('to_status',)
