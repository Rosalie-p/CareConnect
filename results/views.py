import os

from django.db import transaction
from django.db.models import Q
from django.http import FileResponse
from rest_framework import mixins, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import NotFound, PermissionDenied
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from accounts.permissions import IsLabStaffOrAdmin
from referrals.models import Referral

from .models import LabResult
from .serializers import LabResultSerializer


def results_for(user):
    """The results this user is allowed to see."""
    qs = LabResult.objects.select_related(
        'referral__patient', 'referral__service', 'uploaded_by'
    )
    if user.is_system_admin:
        return qs
    if user.role == user.Role.PATIENT:
        return qs.filter(referral__patient__user=user, released_to_patient=True)
    if user.facility_id:
        f = user.facility_id
        return qs.filter(
            Q(referral__referring_facility_id=f) | Q(referral__receiving_facility_id=f)
        )
    return qs.none()


class LabResultViewSet(
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.ListModelMixin,
    viewsets.GenericViewSet,
):
    """
    GET  /api/results/?referral=5
    POST /api/results/                    multipart: referral, summary, findings, file
    POST /api/results/{id}/release/       make it visible to the patient
    GET  /api/results/{id}/download/      authenticated file download
    Uploading a result marks the referral as completed.
    """
    serializer_class = LabResultSerializer

    def get_permissions(self):
        if self.action == 'create':
            return [IsAuthenticated(), IsLabStaffOrAdmin()]
        return [IsAuthenticated()]

    def get_queryset(self):
        qs = results_for(self.request.user)
        referral_id = self.request.query_params.get('referral')
        if referral_id:
            qs = qs.filter(referral_id=referral_id)
        return qs

    @transaction.atomic
    def perform_create(self, serializer):
        user = self.request.user
        result = serializer.save(uploaded_by=user)
        result.referral.change_status(
            Referral.Status.COMPLETED, user, 'Result uploaded'
        )

    @action(detail=True, methods=['post'])
    def release(self, request, pk=None):
        result = self.get_object()
        user = request.user
        at_lab = (
            user.role == user.Role.LAB_STAFF
            and user.facility_id == result.referral.receiving_facility_id
        )
        if not (user.is_system_admin or at_lab):
            raise PermissionDenied('Only the lab that produced the result can release it.')
        result.released_to_patient = True
        result.save(update_fields=['released_to_patient'])
        return Response(self.get_serializer(result).data)

    @action(detail=True, methods=['get'])
    def download(self, request, pk=None):
        result = self.get_object()  # scoped, so outsiders get 404
        if not result.file:
            raise NotFound('This result has no file.')
        return FileResponse(
            result.file.open('rb'),
            as_attachment=True,
            filename=os.path.basename(result.file.name),
        )
