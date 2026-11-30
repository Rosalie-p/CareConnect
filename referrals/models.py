from django.db import models
from django.conf import settings

from facilities.models import Facility, Service
from patients.models import Patient
from django.core.exceptions import ValidationError


class Referral(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        ACCEPTED = 'accepted', 'Accepted'
        IN_PROGRESS = 'in_progress', 'In Progress'
        COMPLETED = 'completed', 'Completed'
        REJECTED = 'rejected', 'Rejected'
        CANCELLED = 'cancelled', 'Cancelled'

    class Urgency(models.TextChoices):
        ROUTINE = 'routine', 'Routine'
        URGENT = 'urgent', 'Urgent'
        EMERGENCY = 'emergency', 'Emergency'

    patient = models.ForeignKey(
        Patient, on_delete=models.PROTECT, related_name='referrals'
    )
    referring_facility = models.ForeignKey(
        Facility, on_delete=models.PROTECT, related_name='referrals_sent'
    )
    receiving_facility = models.ForeignKey(
        Facility, on_delete=models.PROTECT, related_name='referrals_received'
    )
    service = models.ForeignKey(
        Service, on_delete=models.PROTECT, related_name='referrals'
    )
    referred_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='referrals_created'
    )

    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    urgency = models.CharField(max_length=20, choices=Urgency.choices, default=Urgency.ROUTINE)
    clinical_notes = models.TextField(blank=True)
    rejection_reason = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    ALLOWED_TRANSITIONS = {
        'pending': ['accepted', 'rejected', 'cancelled'],
        'accepted': ['in_progress', 'cancelled'],
        'in_progress': ['completed', 'cancelled'],
        'completed': [],
        'rejected': [],
        'cancelled': [],
    }
    class Meta:
        ordering = ['-created_at']

    def clean(self):
        # Rule 3: status can only move along allowed transitions
        if self.pk:
            old_status = Referral.objects.get(pk=self.pk).status
            if old_status != self.status and self.status not in self.ALLOWED_TRANSITIONS[old_status]:
                raise ValidationError(
                    f'Cannot change status from {old_status} to {self.status}.'
                )

        # Let Django's own "required" messages show if fields are empty
        if not (self.receiving_facility_id and self.service_id):
            return

        # Rule 1: can't refer a patient to the same facility
        if self.referring_facility_id == self.receiving_facility_id:
            raise ValidationError(
                'The receiving facility must be different from the referring facility.'
            )

        # Rule 2: the receiving facility must offer the requested service.
        if not self.receiving_facility.services.filter(id=self.service_id).exists():
            raise ValidationError(
                'The receiving facility does not offer the requested service.'
            )   
       
class ReferralStatusHistory(models.Model):
    referral = models.ForeignKey(
        Referral, on_delete=models.CASCADE, related_name='status_history'
    )
    from_status = models.CharField(max_length=20, choices=Referral.Status.choices)
    to_status = models.CharField(max_length=20, choices=Referral.Status.choices)
    # changed_by, a ForeignKey to settings.AUTH_USER_MODEL
    #       (on_delete=models.PROTECT, related_name='status_changes')
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='status_changes'
    )
    #: changed_at, a DateTimeField that is set automatically when created
    changed_at = models.DateTimeField(auto_now_add=True)
    note = models.TextField(blank=True)

    class Meta:
        ordering = ['-changed_at']
        verbose_name_plural = 'referral status histories'

    def __str__(self):
        return f'{self.referral_id}: {self.from_status} → {self.to_status}'       