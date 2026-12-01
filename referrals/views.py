from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.permissions import IsClinicianOrAdmin

from .models import Referral
from .scope import referrals_for
from .serializers import (
    ReferralSerializer,
    ReferralStatusHistorySerializer,
    StatusChangeSerializer,
)


class ReferralViewSet(viewsets.ModelViewSet):
    """
    GET  /api/referrals/?status=pending&urgency=urgent&direction=sent|received
    POST /api/referrals/                  create (healthcare workers / admins)
    POST /api/referrals/{id}/status/      {"status": "accepted", "note": "..."}
    GET  /api/referrals/{id}/history/     who changed the status, and when
    Referrals are never edited or deleted directly: only their status moves.
    """
    serializer_class = ReferralSerializer
    http_method_names = ['get', 'post', 'head', 'options']

    def get_permissions(self):
        if self.action == 'create':
            return [IsAuthenticated(), IsClinicianOrAdmin()]
        return [IsAuthenticated()]

    def get_queryset(self):
        user = self.request.user
        qs = referrals_for(user)
        params = self.request.query_params
        if params.get('status'):
            qs = qs.filter(status=params['status'])
        if params.get('urgency'):
            qs = qs.filter(urgency=params['urgency'])
        if user.facility_id and params.get('direction') == 'sent':
            qs = qs.filter(referring_facility_id=user.facility_id)
        elif user.facility_id and params.get('direction') == 'received':
            qs = qs.filter(receiving_facility_id=user.facility_id)
        return qs

    def perform_create(self, serializer):
        serializer.save(referred_by=self.request.user)

    @action(detail=True, methods=['post'], url_path='status', url_name='status')
    def change_status(self, request, pk=None):
        referral = self.get_object()
        serializer = StatusChangeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        new_status = serializer.validated_data['status']
        note = serializer.validated_data['note']

        self._check_status_permission(request.user, referral, new_status)

        if new_status == Referral.Status.REJECTED and not note.strip():
            raise ValidationError({'note': 'A reason is required when rejecting a referral.'})

        try:
            referral.change_status(new_status, request.user, note)
        except DjangoValidationError as exc:
            raise ValidationError(exc.messages)

        return Response(self.get_serializer(referral).data)

    @action(detail=True, methods=['get'])
    def history(self, request, pk=None):
        referral = self.get_object()
        history = referral.status_history.select_related('changed_by')
        return Response(ReferralStatusHistorySerializer(history, many=True).data)

    @staticmethod
    def _check_status_permission(user, referral, new_status):
        if user.is_system_admin:
            return
        if user.role == user.Role.PATIENT:
            raise PermissionDenied('Patients cannot change referral status.')
        if new_status == Referral.Status.CANCELLED:
            allowed = user.facility_id == referral.referring_facility_id
        else:
            # accept / reject / start / complete belong to the receiving facility
            allowed = user.facility_id == referral.receiving_facility_id
        if not allowed:
            raise PermissionDenied('You are not allowed to make this status change.')
