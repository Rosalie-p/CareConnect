from rest_framework import viewsets

from accounts.permissions import IsAdminOrReadOnly

from .models import Facility, Service
from .serializers import FacilitySerializer, ServiceSerializer


class ServiceViewSet(viewsets.ModelViewSet):
    queryset = Service.objects.all().order_by('name')
    serializer_class = ServiceSerializer
    permission_classes = [IsAdminOrReadOnly]
    http_method_names = ['get', 'post', 'put', 'patch', 'head', 'options']


class FacilityViewSet(viewsets.ModelViewSet):
    """
    GET /api/facilities/?type=lab&county=Nairobi&service=3&search=central
    Only admins can create or edit facilities.
    """
    serializer_class = FacilitySerializer
    permission_classes = [IsAdminOrReadOnly]
    http_method_names = ['get', 'post', 'put', 'patch', 'head', 'options']

    def get_queryset(self):
        qs = Facility.objects.prefetch_related('services')
        params = self.request.query_params
        if not self.request.user.is_system_admin:
            qs = qs.filter(is_active=True)
        if params.get('type'):
            qs = qs.filter(facility_type=params['type'])
        if params.get('county'):
            qs = qs.filter(county__iexact=params['county'])
        if params.get('service'):
            qs = qs.filter(services__id=params['service'])
        if params.get('search'):
            qs = qs.filter(name__icontains=params['search'])
        return qs.distinct()
