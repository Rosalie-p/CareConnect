import os

from django.urls import reverse
from rest_framework import serializers

from referrals.models import Referral
from referrals.scope import referrals_for

from .models import LabResult

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB
ALLOWED_EXTENSIONS = ('.pdf', '.png', '.jpg', '.jpeg')


class LabResultSerializer(serializers.ModelSerializer):
    patient_name = serializers.StringRelatedField(source='referral.patient', read_only=True)
    service_name = serializers.StringRelatedField(source='referral.service', read_only=True)
    uploaded_by_name = serializers.StringRelatedField(source='uploaded_by', read_only=True)
    has_file = serializers.SerializerMethodField()
    download_url = serializers.SerializerMethodField()

    class Meta:
        model = LabResult
        fields = [
            'id', 'referral', 'patient_name', 'service_name',
            'summary', 'findings', 'file', 'has_file', 'download_url',
            'released_to_patient', 'uploaded_by', 'uploaded_by_name', 'created_at',
        ]
        read_only_fields = ['uploaded_by', 'released_to_patient', 'created_at']
        extra_kwargs = {'file': {'write_only': True, 'required': False}}

    def get_has_file(self, obj):
        return bool(obj.file)

    def get_download_url(self, obj):
        if not obj.file:
            return None
        url = reverse('result-download', args=[obj.pk])
        request = self.context.get('request')
        return request.build_absolute_uri(url) if request else url

    def validate_file(self, value):
        if value.size > MAX_FILE_SIZE:
            raise serializers.ValidationError('File too large (max 10 MB).')
        ext = os.path.splitext(value.name)[1].lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise serializers.ValidationError('Allowed file types: PDF, PNG, JPG.')
        return value

    def validate(self, attrs):
        user = self.context['request'].user
        referral = attrs['referral']

        if not referrals_for(user).filter(pk=referral.pk).exists():
            raise serializers.ValidationError({'referral': 'Referral not found.'})
        if not user.is_system_admin and user.facility_id != referral.receiving_facility_id:
            raise serializers.ValidationError(
                'Only staff at the receiving facility can upload results.'
            )
        if referral.status != Referral.Status.IN_PROGRESS:
            raise serializers.ValidationError(
                {'referral': 'Results can only be uploaded while the referral is in progress.'}
            )
        if not attrs.get('file') and not attrs.get('findings'):
            raise serializers.ValidationError('Provide a file, written findings, or both.')
        return attrs
