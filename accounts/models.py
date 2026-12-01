from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    class Role(models.TextChoices):
        HEALTHCARE_WORKER = 'healthcare_worker', 'Healthcare Worker'
        LAB_STAFF = 'lab_staff', 'Lab/Diagnostic Staff'
        PATIENT = 'patient', 'Patient'
        ADMIN = 'admin', 'Administrator'

    role = models.CharField(
        max_length=30,
        choices=Role.choices,
        default=Role.PATIENT
    )
    phone = models.CharField(max_length=20, blank=True)

    # The facility a staff member works at (empty for patients and some admins)
    facility = models.ForeignKey(
        'facilities.Facility',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='staff',
    )

    @property
    def is_system_admin(self):
        return self.is_superuser or self.role == self.Role.ADMIN
