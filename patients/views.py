from django.db.models import Q
from rest_framework import viewsets
from rest_framework.exceptions import ValidationError

from accounts.permissions import IsClinicianOrAdminOrReadOnly

from .scope import patients_for
from .serializers import PatientSerializer


class PatientViewSet(viewsets.ModelViewSet):
    """
    GET /api/patients/?search=kirui
    Clinicians/admins can register and edit; lab staff and patients can only read.
    Patient records are never deleted through the API.
    """
    serializer_class = PatientSerializer
    permission_classes = [IsClinicianOrAdminOrReadOnly]
    http_method_names = ['get', 'post', 'put', 'patch', 'head', 'options']

    def get_queryset(self):
        qs = patients_for(self.request.user)
        search = self.request.query_params.get('search')
        if search:
            qs = qs.filter(
                Q(first_name__icontains=search)
                | Q(last_name__icontains=search)
                | Q(national_id__icontains=search)
                | Q(birth_certificate_number__icontains=search)
            )
        return qs

    def perform_create(self, serializer):
        user = self.request.user
        if user.facility_id and not user.is_system_admin:
            serializer.save(registered_at=user.facility)
        elif serializer.validated_data.get('registered_at'):
            serializer.save()
        else:
            raise ValidationError({'registered_at': 'This field is required.'})
