from datetime import date

from rest_framework import serializers

from .models import Patient


def calculate_age(dob):
    today = date.today()
    return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))


class PatientSerializer(serializers.ModelSerializer):
    age = serializers.SerializerMethodField()
    is_minor = serializers.SerializerMethodField()
    registered_at_name = serializers.StringRelatedField(source='registered_at', read_only=True)

    class Meta:
        model = Patient
        fields = '__all__'
        read_only_fields = ['user', 'created_at']
        extra_kwargs = {'registered_at': {'required': False}}

    def get_age(self, obj):
        return calculate_age(obj.date_of_birth)

    def get_is_minor(self, obj):
        return calculate_age(obj.date_of_birth) < 18

    def validate_date_of_birth(self, value):
        if value > date.today():
            raise serializers.ValidationError('Date of birth cannot be in the future.')
        return value

    # Empty IDs must be stored as NULL, otherwise two blanks clash on "unique"
    def validate_national_id(self, value):
        return value or None

    def validate_birth_certificate_number(self, value):
        return value or None

    def validate(self, attrs):
        instance = self.instance

        def current(name):
            if name in attrs:
                return attrs[name]
            return getattr(instance, name, '') if instance else ''

        dob = current('date_of_birth')
        if dob and calculate_age(dob) < 18:
            errors = {}
            if not current('guardian_name'):
                errors['guardian_name'] = 'Required for patients under 18.'
            if not current('guardian_phone'):
                errors['guardian_phone'] = 'Required for patients under 18.'
            if errors:
                raise serializers.ValidationError(errors)
        return attrs
