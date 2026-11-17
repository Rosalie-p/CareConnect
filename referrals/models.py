from django.db import models
from django.conf import settings
from django.db import models

from facilities.models import Facility, Service
from patients.models import Patient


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

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.patient} → {self.service} ({self.get_status_display()})'
# Create your models here.
