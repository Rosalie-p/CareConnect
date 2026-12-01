from rest_framework import serializers

from .models import Facility, Service


class ServiceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Service
        fields = ['id', 'name', 'category', 'description']


class FacilitySerializer(serializers.ModelSerializer):
    # Send a list of service IDs to set which services a facility offers
    services = serializers.PrimaryKeyRelatedField(
        many=True, queryset=Service.objects.all(), required=False
    )
    # Read-only readable version for the frontend
    service_details = ServiceSerializer(source='services', many=True, read_only=True)

    class Meta:
        model = Facility
        fields = [
            'id', 'name', 'facility_type', 'level', 'county', 'address',
            'phone', 'email', 'is_active', 'services', 'service_details',
        ]
