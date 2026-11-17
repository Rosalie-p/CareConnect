from django.db import models

class Service(models.Model):
    class Category(models.TextChoices):
        LABORATORY = 'laboratory', 'Laboratory Test'
        IMAGING = 'imaging', 'Imaging'
        CONSULTATION = 'consultation', 'Specialist Consultation'
        OTHER = 'other', 'Other'

    name = models.CharField(max_length=150, unique=True)
    category = models.CharField(max_length=20, choices=Category.choices)
    description = models.TextField(blank=True)

    def __str__(self):
        return self.name
class Facility(models.Model):
    class FacilityType(models.TextChoices):
        HOSPITAL = 'hospital', 'Hospital'
        CLINIC = 'clinic', 'Clinic'
        LAB = 'lab', 'Laboratory'
        IMAGING = 'imaging', 'Imaging Centre'

    class Level(models.IntegerChoices):
        LEVEL_2 = 2, 'Level 2'
        LEVEL_3 = 3, 'Level 3'

    name = models.CharField(max_length=200)
    facility_type = models.CharField(max_length=20, choices=FacilityType.choices)
    level = models.IntegerField(choices=Level.choices)
    county = models.CharField(max_length=100)
    address = models.TextField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    email = models.EmailField(blank=True)
    is_active = models.BooleanField(default=True)
    services = models.ManyToManyField(Service, blank=True, related_name='facilities')

    class Meta:
        verbose_name_plural = 'Facilities'
        ordering = ['name']

    def __str__(self):
        return self.name

# Create your models here.
