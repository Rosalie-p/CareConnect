from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ('CareConnect info', {'fields': ('role', 'phone', 'facility')}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('CareConnect info', {'fields': ('role', 'phone', 'facility')}),
    )
    list_display = ('username', 'email', 'role', 'facility', 'is_staff')
    list_filter = UserAdmin.list_filter + ('role',)
