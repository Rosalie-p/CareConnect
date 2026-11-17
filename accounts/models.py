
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
