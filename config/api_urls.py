from django.urls import include, path
from rest_framework.routers import DefaultRouter

from accounts.views import LoginView, LogoutView, MeView
from facilities.views import FacilityViewSet, ServiceViewSet
from patients.views import PatientViewSet
from referrals.views import ReferralViewSet
from results.views import LabResultViewSet

router = DefaultRouter()
router.register('facilities', FacilityViewSet, basename='facility')
router.register('services', ServiceViewSet, basename='service')
router.register('patients', PatientViewSet, basename='patient')
router.register('referrals', ReferralViewSet, basename='referral')
router.register('results', LabResultViewSet, basename='result')

urlpatterns = [
    path('auth/login/', LoginView.as_view(), name='login'),
    path('auth/logout/', LogoutView.as_view(), name='logout'),
    path('auth/me/', MeView.as_view(), name='me'),
    path('', include(router.urls)),
]
