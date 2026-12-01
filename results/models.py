from django.conf import settings
from django.db import models

from referrals.models import Referral


class LabResult(models.Model):
    referral = models.ForeignKey(
        Referral, on_delete=models.PROTECT, related_name='results'
    )
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='results_uploaded'
    )
    summary = models.CharField(max_length=255)
    findings = models.TextField(blank=True)
    file = models.FileField(upload_to='results/%Y/%m/', blank=True)
    # Patients only see a result after the lab/clinician releases it
    released_to_patient = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'Result for referral {self.referral_id}: {self.summary}'
