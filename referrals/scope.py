from django.db.models import Q

from .models import Referral


def referrals_for(user):
    """The referrals this user is allowed to see."""
    qs = Referral.objects.select_related(
        'patient', 'referring_facility', 'receiving_facility', 'service', 'referred_by'
    )
    if user.is_system_admin:
        return qs
    if user.role == user.Role.PATIENT:
        return qs.filter(patient__user=user)
    if user.facility_id:
        f = user.facility_id
        return qs.filter(Q(referring_facility_id=f) | Q(receiving_facility_id=f))
    return qs.none()
