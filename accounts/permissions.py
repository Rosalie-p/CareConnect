from rest_framework.permissions import SAFE_METHODS, BasePermission


def _authenticated(request):
    return bool(request.user and request.user.is_authenticated)


class IsAdminOrReadOnly(BasePermission):
    """Anyone logged in can read; only admins can change."""

    def has_permission(self, request, view):
        if not _authenticated(request):
            return False
        return request.method in SAFE_METHODS or request.user.is_system_admin


class IsClinicianOrAdmin(BasePermission):
    """Healthcare workers and admins only."""

    def has_permission(self, request, view):
        if not _authenticated(request):
            return False
        u = request.user
        return u.is_system_admin or u.role == u.Role.HEALTHCARE_WORKER


class IsClinicianOrAdminOrReadOnly(BasePermission):
    """Anyone logged in can read; healthcare workers and admins can change."""

    def has_permission(self, request, view):
        if not _authenticated(request):
            return False
        if request.method in SAFE_METHODS:
            return True
        u = request.user
        return u.is_system_admin or u.role == u.Role.HEALTHCARE_WORKER


class IsLabStaffOrAdmin(BasePermission):
    """Lab/diagnostic staff and admins only."""

    def has_permission(self, request, view):
        if not _authenticated(request):
            return False
        u = request.user
        return u.is_system_admin or u.role == u.Role.LAB_STAFF
