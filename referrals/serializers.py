from rest_framework import serializers

from patients.scope import patients_for

from .models import Referral, ReferralStatusHistory


class ReferralSerializer(serializers.ModelSerializer):
    patient_name = serializers.StringRelatedField(source='patient', read_only=True)
    referring_facility_name = serializers.StringRelatedField(source='referring_facility', read_only=True)
    receiving_facility_name = serializers.StringRelatedField(source='receiving_facility', read_only=True)
    service_name = serializers.StringRelatedField(source='service', read_only=True)
    referred_by_name = serializers.StringRelatedField(source='referred_by', read_only=True)

    class Meta:
        model = Referral
        fields = [
            'id', 'patient', 'patient_name',
            'referring_facility', 'referring_facility_name',
            'receiving_facility', 'receiving_facility_name',
            'service', 'service_name',
            'referred_by', 'referred_by_name',
            'status', 'urgency', 'clinical_notes', 'rejection_reason',
            'created_at', 'updated_at',
        ]
        read_only_fields = ['referred_by', 'status', 'rejection_reason', 'created_at', 'updated_at']
        extra_kwargs = {
            'referring_facility': {'required': False},
            'clinical_notes': {'required': True, 'allow_blank': False},
        }

    def validate(self, attrs):
        user = self.context['request'].user
        patient = attrs['patient']
        receiving = attrs['receiving_facility']
        service = attrs['service']
        referring = attrs.get('referring_facility')

        # Staff always refer from their own facility; admins must say which one
        if user.is_system_admin:
            if referring is None:
                raise serializers.ValidationError(
                    {'referring_facility': 'This field is required.'}
                )
        else:
            if not user.facility_id:
                raise serializers.ValidationError('Your account is not linked to a facility.')
            if referring and referring.pk != user.facility_id:
                raise serializers.ValidationError(
                    {'referring_facility': 'You can only refer from your own facility.'}
                )
            referring = user.facility

        if not patients_for(user).filter(pk=patient.pk).exists():
            raise serializers.ValidationError({'patient': 'Patient not found.'})

        if referring.pk == receiving.pk:
            raise serializers.ValidationError(
                'The receiving facility must be different from the referring facility.'
            )
        if not receiving.is_active:
            raise serializers.ValidationError(
                {'receiving_facility': 'This facility is not active.'}
            )
        if not receiving.services.filter(pk=service.pk).exists():
            raise serializers.ValidationError(
                {'service': 'The receiving facility does not offer this service.'}
            )

        attrs['referring_facility'] = referring
        return attrs


class StatusChangeSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=Referral.Status.choices)
    note = serializers.CharField(required=False, allow_blank=True, default='')


class ReferralStatusHistorySerializer(serializers.ModelSerializer):
    changed_by_name = serializers.StringRelatedField(source='changed_by', read_only=True)

    class Meta:
        model = ReferralStatusHistory
        fields = ['id', 'from_status', 'to_status', 'changed_by', 'changed_by_name', 'changed_at', 'note']
