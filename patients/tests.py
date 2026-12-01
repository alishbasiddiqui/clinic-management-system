

from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from clinic.models import ClinicProfile
from .models import Patient, Payment, DoctorAssignment


class PatientRegistrationTests(TestCase):

    def setUp(self):
        User = get_user_model()

        self.receptionist = User.objects.create_user(
            username="receptionist",
            password="testpassword123",
        )
        ClinicProfile.objects.create(
            user=self.receptionist,
            role=ClinicProfile.RECEPTIONIST,
        )

        self.main_doctor = User.objects.create_user(
            username="main_doctor",
            password="testpassword123",
        )

        ClinicProfile.objects.create(
            user=self.main_doctor,
            role="DOCTOR",
            doctor_type="main_doctor",
        )

        self.client.force_login(self.receptionist)

    def test_registration_page_opens(self):
        response = self.client.get(
            reverse("patients:register_patient")
        )

        self.assertEqual(response.status_code, 200)

    def test_patient_registration_saves_all_records(self):
        response = self.client.post(
            reverse("patients:register_patient"),
            {
                "name": "Test Patient",
                "gender": "male",
                "age": 25,
                "is_emergency": "on",
                "payment_amount": "500.00",
                "payment_method": "cash",
                "payment_status": "paid",
                "doctor_type": "main_doctor",
            },
        )

        self.assertEqual(response.status_code, 302)

        patient = Patient.objects.get(name="Test Patient")

        self.assertTrue(patient.token)
        self.assertTrue(patient.is_emergency)
        self.assertTrue(patient.patient_code.startswith("PAT-"))

        self.assertEqual(
            Payment.objects.filter(patient=patient).count(),
            1,
        )

        assignment = DoctorAssignment.objects.get(patient=patient)

        self.assertEqual(
            assignment.doctor_type,
            "main_doctor",
        )

        self.assertEqual(
            assignment.assigned_doctor,
            self.main_doctor,
        )

    def test_registration_blocked_after_50_patients(self):
        for i in range(50):
            Patient.objects.create(
                name=f"Existing Patient {i}",
                gender="male",
                age=25,
            )

        response = self.client.post(
            reverse("patients:register_patient"),
            {
                "name": "51st Patient",
                "gender": "male",
                "age": 25,
                "payment_amount": "500.00",
                "payment_method": "cash",
                "payment_status": "paid",
                "doctor_type": "main_doctor",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Patient.objects.count(), 50)

        self.assertFalse(
            Patient.objects.filter(name="51st Patient").exists()
        )

    @patch("patients.views.timezone.localdate")
    def test_registration_allowed_on_next_day(self, mock_localdate):
        today = timezone.now().date()
        tomorrow = today + timedelta(days=1)

        mock_localdate.return_value = tomorrow

        for i in range(50):
            Patient.objects.create(
                name=f"Existing Patient {i}",
                gender="male",
                age=25,
            )

        response = self.client.post(
            reverse("patients:register_patient"),
            {
                "name": "Next Day Patient",
                "gender": "male",
                "age": 25,
                "payment_amount": "500.00",
                "payment_method": "cash",
                "payment_status": "paid",
                "doctor_type": "main_doctor",
            },
        )

        self.assertEqual(response.status_code, 302)

        self.assertTrue(
            Patient.objects.filter(name="Next Day Patient").exists()
        )

    def test_normal_patients_receive_sequential_daily_tokens(self):
        registration_url = reverse("patients:register_patient")

        for name in ["Normal Patient 1", "Normal Patient 2"]:
            response = self.client.post(
                registration_url,
                {
                    "name": name,
                    "gender": "male",
                    "age": 25,
                    "payment_amount": "500.00",
                    "payment_method": "cash",
                    "payment_status": "paid",
                    "doctor_type": "main_doctor",
                },
            )
            self.assertEqual(response.status_code, 302)

        first_patient = Patient.objects.get(name="Normal Patient 1")
        second_patient = Patient.objects.get(name="Normal Patient 2")

        self.assertEqual(first_patient.token_number, 1)
        self.assertEqual(second_patient.token_number, 2)

        self.assertEqual(first_patient.token_date, timezone.localdate())
        self.assertEqual(second_patient.token_date, timezone.localdate())

    def test_emergency_patient_does_not_receive_normal_token(self):
        response = self.client.post(
            reverse("patients:register_patient"),
            {
                "name": "Emergency Patient",
                "gender": "male",
                "age": 30,
                "is_emergency": "on",
                "payment_amount": "500.00",
                "payment_method": "cash",
                "payment_status": "paid",
                "doctor_type": "main_doctor",
            },
        )

        self.assertEqual(response.status_code, 302)

        patient = Patient.objects.get(name="Emergency Patient")

        self.assertTrue(patient.is_emergency)
        self.assertIsNone(patient.token_number)
        self.assertIsNone(patient.token_date)


class PatientDataAccessTests(TestCase):

    def setUp(self):
        User = get_user_model()
        self.patient = Patient.objects.create(
            name="Protected Patient",
            gender="female",
            age=30,
        )
        self.urls = [
            reverse("patients:register_patient"),
            reverse("patients:patient_list"),
            reverse("patients:patient_detail", args=[self.patient.pk]),
            reverse("patients:payment_list"),
            reverse("patients:assignment_list"),
        ]
        self.doctor = User.objects.create_user(
            username="restricted_doctor",
            password="testpassword123",
        )
        ClinicProfile.objects.create(
            user=self.doctor,
            role=ClinicProfile.DOCTOR,
            doctor_type=ClinicProfile.MAIN_DOCTOR,
        )

    def test_patient_and_payment_routes_require_receptionist_login(self):
        for url in self.urls:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 302)
                self.assertTrue(response.url.startswith("/login/"))

    def test_doctors_cannot_access_receptionist_patient_and_payment_routes(self):
        self.client.force_login(self.doctor)

        for url in self.urls:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 403)
