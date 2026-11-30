

from functools import wraps

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Max
from django.core.exceptions import PermissionDenied
from django.shortcuts import render, redirect, get_object_or_404
from django.utils import timezone

from clinic.models import ClinicProfile
from .models import Patient, Payment, DoctorAssignment
from .forms import PatientRegistrationForm


def receptionist_required(view_func):
    @login_required(login_url="login")
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        try:
            profile = request.user.clinic_profile
        except ClinicProfile.DoesNotExist:
            raise PermissionDenied

        if profile.role != ClinicProfile.RECEPTIONIST:
            raise PermissionDenied

        return view_func(request, *args, **kwargs)

    return wrapper


@receptionist_required
def register_patient(request):
    today = timezone.localdate()

    daily_patient_count = Patient.objects.filter(
        registered_at__date=today
    ).count()

    if request.method == "POST":
        form = PatientRegistrationForm(request.POST)

        if daily_patient_count >= 50:
            messages.error(
                request,
                "Daily registration limit reached. Maximum 50 patients are allowed per day."
            )

        elif form.is_valid():
            doctor_type = form.cleaned_data["doctor_type"]
            User = get_user_model()

            assigned_doctor = User.objects.filter(
                clinic_profile__role="DOCTOR",
                clinic_profile__doctor_type=doctor_type,
            ).first()

            if assigned_doctor is None:
                form.add_error(
                    "doctor_type",
                    "Selected doctor account was not found."
                )

            else:
                with transaction.atomic():
                    # Serialize receptionist registrations on PostgreSQL.
                    registration_lock = (
                        ClinicProfile.objects.select_for_update()
                        .filter(role=ClinicProfile.RECEPTIONIST)
                        .order_by("pk")
                        .first()
                    )
                    if registration_lock is None:
                        raise PermissionDenied

                    current_count = Patient.objects.filter(
                        registered_at__date=today
                    ).count()

                    if current_count >= 50:
                        messages.error(
                            request,
                            "Daily registration limit reached. Maximum 50 patients are allowed per day."
                        )

                    else:
                        patient = form.save(commit=False)

                        if patient.is_emergency:
                            patient.token_number = None
                            patient.token_date = None

                        else:
                            last_token = Patient.objects.filter(
                                token_date=today,
                                token_number__isnull=False,
                            ).aggregate(
                                highest_token=Max("token_number")
                            )["highest_token"]

                            patient.token_number = (last_token or 0) + 1
                            patient.token_date = today

                        patient.save()

                        Payment.objects.create(
                            patient=patient,
                            amount=form.cleaned_data["payment_amount"],
                            payment_method=form.cleaned_data["payment_method"],
                            payment_status=form.cleaned_data["payment_status"],
                        )

                        DoctorAssignment.objects.create(
                            patient=patient,
                            doctor_type=doctor_type,
                            assigned_doctor=assigned_doctor,
                        )

                        if patient.is_emergency:
                            success_message = (
                                "Emergency patient registered successfully. "
                                "No normal token was generated."
                            )
                        else:
                            success_message = (
                                f"Patient registered successfully. "
                                f"Token: T{patient.token_number:03d}"
                            )

                        messages.success(request, success_message)

                        return redirect(
                            "patients:patient_detail",
                            pk=patient.pk
                        )

    else:
        form = PatientRegistrationForm()

    return render(
        request,
        "patients/register_patient.html",
        {
            "form": form,
            "daily_patient_count": daily_patient_count,
            "daily_limit": 50,
        }
    )


@receptionist_required
def patient_list(request):
    patients = (
        Patient.objects
        .select_related("doctor_assignment")
        .prefetch_related("payments")
        .order_by("-registered_at")
    )

    return render(
        request,
        "patients/patient_list.html",
        {"patients": patients}
    )


@receptionist_required
def patient_detail(request, pk):
    patient = get_object_or_404(
        Patient.objects
        .select_related("doctor_assignment")
        .prefetch_related("payments"),
        pk=pk
    )

    return render(
        request,
        "patients/patient_detail.html",
        {"patient": patient}
    )


@receptionist_required
def payment_list(request):
    payments = Payment.objects.select_related(
        "patient"
    ).order_by("-payment_date")

    return render(
        request,
        "patients/payment_list.html",
        {"payments": payments}
    )


@receptionist_required
def assignment_list(request):
    assignments = DoctorAssignment.objects.select_related(
        "patient",
        "assigned_doctor",
    ).order_by("-assigned_at")

    return render(
        request,
        "patients/assignment_list.html",
        {"assignments": assignments}
    )
