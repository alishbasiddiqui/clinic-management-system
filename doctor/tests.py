
import importlib.util
import io
import tempfile
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase

from clinic.models import ClinicProfile


def load_consultation_module():
    module_path = Path(__file__).resolve().parents[1] / "doctor_module.py"
    spec = importlib.util.spec_from_file_location(
        "consultation_prescription_module",
        module_path
    )
    module = importlib.util.module_from_spec(spec)
    assert spec is not None and spec.loader is not None
    spec.loader.exec_module(module)
    return module


class ConsultationPrescriptionModuleTests(SimpleTestCase):

    def test_get_doctor_patients_is_case_insensitive(self):
        module = load_consultation_module()
        patients = [
            {"token": 101, "name": "Ali Khan", "doctor": "Dr. Ahmed", "status": "Waiting"},
            {"token": 102, "name": "Sara Malik", "doctor": "dr. usman", "status": "Waiting"},
            {"token": 103, "name": "Usman Ali", "doctor": "DR. AHMED", "status": "Waiting"},
        ]

        assigned = module.get_doctor_patients(patients, "dr. ahmed")

        self.assertEqual([patient["token"] for patient in assigned], [101, 103])

    def test_find_patient_returns_matching_token_for_assigned_doctor(self):
        module = load_consultation_module()
        patients = [
            {"token": 101, "name": "Ali Khan", "doctor": "Dr. Ahmed", "status": "Waiting"},
            {"token": 202, "name": "Sara Malik", "doctor": "Dr. Usman", "status": "Waiting"},
        ]

        with patch("builtins.input", return_value="101"):
            patient = module.find_patient(patients, "Dr. Ahmed")

        self.assertIsNotNone(patient)
        self.assertEqual(patient["name"], "Ali Khan")

    def test_view_waiting_patients_prioritizes_emergency_cases(self):
        module = load_consultation_module()
        patients = [
            {"token": 101, "name": "Ali Khan", "problem": "Fever", "priority": "Normal", "doctor": "Dr. Ahmed", "status": "Waiting"},
            {"token": 202, "name": "Sara Malik", "problem": "Difficulty breathing", "priority": "Emergency", "doctor": "Dr. Ahmed", "status": "Waiting"},
            {"token": 303, "name": "Usman Ali", "problem": "Back pain", "priority": "Normal", "doctor": "Dr. Usman", "status": "Waiting"},
        ]

        output = io.StringIO()
        with redirect_stdout(output):
            module.view_waiting_patients(patients, "Dr. Ahmed")

        text = output.getvalue()
        self.assertIn("Sara Malik", text)
        self.assertIn("Ali Khan", text)
        self.assertLess(text.index("Sara Malik"), text.index("Ali Khan"))

    def test_examine_patient_records_findings_and_updates_status(self):
        module = load_consultation_module()
        patient = {
            "token": 11,
            "name": "Ali Khan",
            "doctor": "Dr. Ahmed",
            "status": "Waiting",
            "examination": "",
            "priority": "Normal",
        }

        with patch.object(module, "save_patients", return_value=True), \
             patch("builtins.input", side_effect=["11", "High fever and mild dehydration"]):
            output = io.StringIO()
            with redirect_stdout(output):
                module.examine_patient([patient], "Dr. Ahmed")

        self.assertEqual(patient["status"], "In Consultation")
        self.assertEqual(patient["examination"], "High fever and mild dehydration")
        self.assertIn("Examination findings saved.", output.getvalue())

    def test_load_patients_creates_sample_data_when_file_missing(self):
        module = load_consultation_module()

        with tempfile.TemporaryDirectory() as temp_dir:
            missing_file = Path(temp_dir) / "missing_clinic_data.json"
            module.DATA_FILE = missing_file
            patients = module.load_patients()

        self.assertIsInstance(patients, list)
        self.assertGreater(len(patients), 0)
        self.assertEqual(patients[0]["doctor"], "Dr. Ahmed")


class ClinicWorkflowTests(TestCase):

    def test_anonymous_user_cannot_access_doctor_dashboard(self):
        response = self.client.get("/doctor-dashboard/")

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url.split("?")[0], "/")

    def test_receptionist_cannot_access_doctor_dashboard(self):
        user = get_user_model().objects.create_user(
            username="receptionist_test",
            password="StrongPass1!"
        )

        ClinicProfile.objects.create(
            user=user,
            role=ClinicProfile.RECEPTIONIST
        )

        self.client.force_login(user)

        response = self.client.get("/doctor-dashboard/")

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url.split("?")[0], "/")

    def test_doctor_dashboard_requires_doctor_role(self):
        user = get_user_model().objects.create_user(
            username="main_doctor_test",
            password="StrongPass1!"
        )

        ClinicProfile.objects.create(
            user=user,
            role=ClinicProfile.DOCTOR,
            doctor_type=ClinicProfile.MAIN_DOCTOR
        )

        self.client.force_login(user)

        response = self.client.get("/doctor-dashboard/")

        self.assertEqual(response.status_code, 200)
