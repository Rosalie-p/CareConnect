from django.db.models import Q

from .models import Patient


def patients_for(user):
    """The patients this user is allowed to see."""
    if user.is_system_admin:
        return Patient.objects.all()
    if user.role == user.Role.PATIENT:
        return Patient.objects.filter(user=user)
    if user.facility_id:
        f = user.facility_id
        return Patient.objects.filter(
            Q(registered_at_id=f)
            | Q(referrals__referring_facility_id=f)
            | Q(referrals__receiving_facility_id=f)
        ).distinct()
    return Patient.objects.none()
