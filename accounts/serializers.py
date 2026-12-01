from rest_framework import serializers

from .models import User


class UserSerializer(serializers.ModelSerializer):
    facility_name = serializers.StringRelatedField(source='facility', read_only=True)
    patient_id = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            'id', 'username', 'first_name', 'last_name', 'email',
            'role', 'phone', 'facility', 'facility_name', 'patient_id',
        ]
        read_only_fields = fields

    def get_patient_id(self, obj):
        profile = getattr(obj, 'patient_profile', None)
        return profile.id if profile else None


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True, trim_whitespace=False)
