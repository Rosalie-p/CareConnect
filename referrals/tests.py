import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from rest_framework.test import APITestCase

from facilities.models import Facility, Service
from patients.models import Patient
from referrals.models import Referral

User = get_user_model()
TEMP_MEDIA = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=TEMP_MEDIA)
class CareConnectAPITests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.xray = Service.objects.create(name='Chest X-Ray', category='imaging')
        cls.mri = Service.objects.create(name='MRI Scan', category='imaging')

        cls.clinic = Facility.objects.create(
            name='Mathare Clinic', facility_type='clinic', level=2, county='Nairobi')
        cls.lab = Facility.objects.create(
            name='Central Lab', facility_type='lab', level=3, county='Nairobi')
        cls.other = Facility.objects.create(
            name='Other Hospital', facility_type='hospital', level=3, county='Kisumu')
        cls.lab.services.add(cls.xray)  # the lab does NOT offer MRI

        pw = 'pass12345'
        cls.doctor = User.objects.create_user(
            'doctor', password=pw, role='healthcare_worker', facility=cls.clinic)
        cls.tech = User.objects.create_user(
            'tech', password=pw, role='lab_staff', facility=cls.lab)
        cls.outsider = User.objects.create_user(
            'outsider', password=pw, role='healthcare_worker', facility=cls.other)
        cls.patient_user = User.objects.create_user(
            'pat', password=pw, role='patient')

        cls.patient = Patient.objects.create(
            first_name='Test', last_name='Patient', date_of_birth='1990-01-01',
            gender='female', registered_at=cls.clinic, user=cls.patient_user)

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEMP_MEDIA, ignore_errors=True)

    # ---------- helpers ----------
    def _referral_payload(self, **overrides):
        data = {
            'patient': self.patient.id,
            'receiving_facility': self.lab.id,
            'service': self.xray.id,
            'urgency': 'routine',
            'clinical_notes': 'Persistent cough, suspected pneumonia',
        }
        data.update(overrides)
        return data

    def _create_referral(self):
        self.client.force_authenticate(self.doctor)
        response = self.client.post('/api/referrals/', self._referral_payload(), format='json')
        self.assertEqual(response.status_code, 201, response.data)
        return response.data['id']

    def _set_status(self, user, referral_id, status, note=''):
        self.client.force_authenticate(user)
        return self.client.post(
            f'/api/referrals/{referral_id}/status/',
            {'status': status, 'note': note}, format='json')

    # ---------- auth ----------
    def test_login_returns_token_and_role(self):
        response = self.client.post(
            '/api/auth/login/', {'username': 'doctor', 'password': 'pass12345'}, format='json')
        self.assertEqual(response.status_code, 200)
        self.assertIn('token', response.data)
        self.assertEqual(response.data['user']['role'], 'healthcare_worker')
        self.assertEqual(response.data['user']['facility_name'], 'Mathare Clinic')

    def test_bad_login_is_rejected(self):
        response = self.client.post(
            '/api/auth/login/', {'username': 'doctor', 'password': 'wrong'}, format='json')
        self.assertEqual(response.status_code, 401)

    def test_api_requires_login(self):
        self.assertEqual(self.client.get('/api/referrals/').status_code, 401)

    def test_token_works_on_requests(self):
        token = self.client.post(
            '/api/auth/login/', {'username': 'doctor', 'password': 'pass12345'},
            format='json').data['token']
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {token}')
        self.assertEqual(self.client.get('/api/auth/me/').status_code, 200)

    # ---------- creating referrals ----------
    def test_doctor_can_create_referral_from_own_facility(self):
        referral_id = self._create_referral()
        referral = Referral.objects.get(pk=referral_id)
        self.assertEqual(referral.referring_facility, self.clinic)
        self.assertEqual(referral.referred_by, self.doctor)
        self.assertEqual(referral.status, 'pending')

    def test_cannot_refer_to_same_facility(self):
        self.client.force_authenticate(self.doctor)
        response = self.client.post(
            '/api/referrals/', self._referral_payload(receiving_facility=self.clinic.id),
            format='json')
        self.assertEqual(response.status_code, 400)

    def test_cannot_refer_for_service_not_offered(self):
        self.client.force_authenticate(self.doctor)
        response = self.client.post(
            '/api/referrals/', self._referral_payload(service=self.mri.id), format='json')
        self.assertEqual(response.status_code, 400)
        self.assertIn('service', response.data)

    def test_lab_staff_cannot_create_referrals(self):
        self.client.force_authenticate(self.tech)
        response = self.client.post('/api/referrals/', self._referral_payload(), format='json')
        self.assertEqual(response.status_code, 403)

    def test_outsider_cannot_see_or_refer_patient(self):
        referral_id = self._create_referral()
        self.client.force_authenticate(self.outsider)
        self.assertEqual(self.client.get(f'/api/referrals/{referral_id}/').status_code, 404)
        response = self.client.post('/api/referrals/', self._referral_payload(), format='json')
        self.assertEqual(response.status_code, 400)

    # ---------- status workflow ----------
    def test_status_flow_records_history(self):
        referral_id = self._create_referral()
        self.assertEqual(self._set_status(self.tech, referral_id, 'accepted').status_code, 200)
        self.assertEqual(self._set_status(self.tech, referral_id, 'in_progress').status_code, 200)

        history = self.client.get(f'/api/referrals/{referral_id}/history/')
        self.assertEqual(len(history.data), 2)
        self.assertEqual(history.data[0]['changed_by_name'], 'tech')

    def test_invalid_jump_is_blocked(self):
        referral_id = self._create_referral()
        response = self._set_status(self.tech, referral_id, 'completed')
        self.assertEqual(response.status_code, 400)

    def test_sender_cannot_accept_own_referral(self):
        referral_id = self._create_referral()
        self.assertEqual(self._set_status(self.doctor, referral_id, 'accepted').status_code, 403)

    def test_receiver_cannot_cancel_but_sender_can(self):
        referral_id = self._create_referral()
        self.assertEqual(self._set_status(self.tech, referral_id, 'cancelled').status_code, 403)
        self.assertEqual(self._set_status(self.doctor, referral_id, 'cancelled').status_code, 200)

    def test_rejection_needs_a_reason(self):
        referral_id = self._create_referral()
        self.assertEqual(self._set_status(self.tech, referral_id, 'rejected').status_code, 400)
        response = self._set_status(self.tech, referral_id, 'rejected', 'Machine down')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['rejection_reason'], 'Machine down')

    def test_patient_cannot_change_status(self):
        referral_id = self._create_referral()
        self.assertEqual(self._set_status(self.patient_user, referral_id, 'cancelled').status_code, 403)

    # ---------- results ----------
    def _upload_result(self, referral_id):
        self.client.force_authenticate(self.tech)
        return self.client.post('/api/results/', {
            'referral': referral_id,
            'summary': 'Chest X-ray: clear',
            'findings': 'No abnormality detected.',
            'file': SimpleUploadedFile('xray.pdf', b'%PDF-1.4 test', content_type='application/pdf'),
        }, format='multipart')

    def test_cannot_upload_result_before_in_progress(self):
        referral_id = self._create_referral()
        self.assertEqual(self._upload_result(referral_id).status_code, 400)

    def test_result_upload_completes_referral(self):
        referral_id = self._create_referral()
        self._set_status(self.tech, referral_id, 'accepted')
        self._set_status(self.tech, referral_id, 'in_progress')
        response = self._upload_result(referral_id)
        self.assertEqual(response.status_code, 201, response.data)
        self.assertTrue(response.data['has_file'])
        self.assertEqual(Referral.objects.get(pk=referral_id).status, 'completed')

    def test_bad_file_type_is_rejected(self):
        referral_id = self._create_referral()
        self._set_status(self.tech, referral_id, 'accepted')
        self._set_status(self.tech, referral_id, 'in_progress')
        self.client.force_authenticate(self.tech)
        response = self.client.post('/api/results/', {
            'referral': referral_id, 'summary': 'x',
            'file': SimpleUploadedFile('virus.exe', b'MZ', content_type='application/octet-stream'),
        }, format='multipart')
        self.assertEqual(response.status_code, 400)

    def test_patient_sees_result_only_after_release_and_can_download(self):
        referral_id = self._create_referral()
        self._set_status(self.tech, referral_id, 'accepted')
        self._set_status(self.tech, referral_id, 'in_progress')
        result_id = self._upload_result(referral_id).data['id']

        # Not released yet: patient sees nothing, referring doctor sees it
        self.client.force_authenticate(self.patient_user)
        self.assertEqual(len(self.client.get('/api/results/').data), 0)
        self.client.force_authenticate(self.doctor)
        self.assertEqual(len(self.client.get('/api/results/').data), 1)

        # Doctor cannot release; lab can
        self.assertEqual(self.client.post(f'/api/results/{result_id}/release/').status_code, 403)
        self.client.force_authenticate(self.tech)
        self.assertEqual(self.client.post(f'/api/results/{result_id}/release/').status_code, 200)

        # Now the patient can list and download it
        self.client.force_authenticate(self.patient_user)
        self.assertEqual(len(self.client.get('/api/results/').data), 1)
        download = self.client.get(f'/api/results/{result_id}/download/')
        self.assertEqual(download.status_code, 200)
        self.assertEqual(b''.join(download.streaming_content), b'%PDF-1.4 test')

        # Someone unrelated cannot download
        self.client.force_authenticate(self.outsider)
        self.assertEqual(self.client.get(f'/api/results/{result_id}/download/').status_code, 404)

    # ---------- patients & facilities ----------
    def test_minor_requires_guardian(self):
        self.client.force_authenticate(self.doctor)
        base = {'first_name': 'Baby', 'last_name': 'Test', 'date_of_birth': '2024-01-01',
                'gender': 'female', 'national_id': '', 'birth_certificate_number': ''}
        self.assertEqual(self.client.post('/api/patients/', base, format='json').status_code, 400)
        base.update(guardian_name='Mum Test', guardian_phone='0700000000')
        response = self.client.post('/api/patients/', base, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        self.assertTrue(response.data['is_minor'])
        self.assertEqual(response.data['registered_at'], self.clinic.id)

    def test_two_patients_without_ids_do_not_clash(self):
        self.client.force_authenticate(self.doctor)
        for name in ('One', 'Two'):
            response = self.client.post('/api/patients/', {
                'first_name': name, 'last_name': 'Adult', 'date_of_birth': '1985-05-05',
                'gender': 'male', 'national_id': ''}, format='json')
            self.assertEqual(response.status_code, 201, response.data)

    def test_only_admin_can_create_facilities(self):
        self.client.force_authenticate(self.doctor)
        payload = {'name': 'New Lab', 'facility_type': 'lab', 'level': 2, 'county': 'Kisii'}
        self.assertEqual(self.client.post('/api/facilities/', payload, format='json').status_code, 403)
        admin = User.objects.create_superuser('boss', password='pass12345')
        self.client.force_authenticate(admin)
        payload['services'] = [self.xray.id]
        response = self.client.post('/api/facilities/', payload, format='json')
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data['service_details'][0]['name'], 'Chest X-Ray')

    def test_facility_filters(self):
        self.client.force_authenticate(self.doctor)
        labs = self.client.get('/api/facilities/?type=lab')
        self.assertEqual([f['name'] for f in labs.data], ['Central Lab'])
        offering_xray = self.client.get(f'/api/facilities/?service={self.xray.id}')
        self.assertEqual([f['name'] for f in offering_xray.data], ['Central Lab'])
