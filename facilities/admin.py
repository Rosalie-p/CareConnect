from django.contrib import admin

from facilities.models import Facility
from facilities.models import Service

# Register your models here.
@admin.register(Facility)
class FacilityAdmin(admin.ModelAdmin):
    list_display = ('name', 'facility_type', 'level', 'county', 'is_active')
    list_filter = ('facility_type', 'level', 'county')
    search_fields = ('name', 'county')
    filter_horizontal = ('services',)
    
@admin.register(Service)
class ServiceAdmin(admin.ModelAdmin):
    list_display = ('name', 'category')
    list_filter = ('category',)
    search_fields = ('name',)
