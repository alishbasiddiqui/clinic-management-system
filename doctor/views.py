
from functools import wraps

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Case, When, Value, IntegerField
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from patients.models import Patient


def doctor_required(view_func):
    @login_required(login_url="/")
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        profile = getattr(request.user, "clinic_profile", None)

        if profile is None or profile.role != "DOCTOR":
            messages.error(
                request,
                "You are not authorized to access the doctor dashboard."
            )
            return redirect("/")

        return view_func(request, *args, **kwargs)

    return wrapper

def get_assigned_patients(user):
    today = timezone.localdate()

    return (
        Patient.objects.filter(
            doctor_assignment__assigned_doctor=user,
            registered_at__date=today,
            status__in=[
                Patient.STATUS_WAITING,
                Patient.STATUS_IN_PROGRESS,
                Patient.STATUS_COMPLETED,
            ],
        )
        .select_related(
            "doctor_assignment",
            "doctor_assignment__assigned_doctor",
        )
        .annotate(
            status_order=Case(
                When(
                    status=Patient.STATUS_IN_PROGRESS,
                    then=Value(0)
                ),
                When(
                    status=Patient.STATUS_WAITING,
                    then=Value(1)
                ),
                When(
                    status=Patient.STATUS_COMPLETED,
                    then=Value(2)
                ),
                default=Value(3),
                output_field=IntegerField(),
            )
        )
        .order_by(
            "status_order",
            "-is_emergency",
            "token_number",
            "registered_at",
        )
    )


@doctor_required
def dashboard(request):
    patients = get_assigned_patients(request.user)

    queue_items = []

    for patient in patients:
        queue_items.append({
            "token_number": patient.token_number,
            "token_display": (
                "Emergency"
                if patient.is_emergency
                else f"T{patient.token_number:03d}"
            ),
            "patient_id": patient.patient_code,
            "patient_name": patient.name,
            "priority": (
                "Emergency" if patient.is_emergency else "Normal"
            ),
            "queue_status": patient.status,
            "registration_time": patient.registered_at,
            "patient": patient,
        })

    next_patient = (
        patients.filter(status=Patient.STATUS_WAITING)
        .order_by(
            "-is_emergency",
            "token_number",
            "registered_at",
        )
        .first()
    )

    context = {
        "queue": {
            "items": queue_items,
            "available": True,
        },
        "next_patient": next_patient,
    }

    return render(request, "doctor_dashboard.html", context)


def get_own_patient(user, patient_id):
    return get_object_or_404(
        Patient.objects.select_related(
            "doctor_assignment",
            "doctor_assignment__assigned_doctor",
        ),
        pk=patient_id,
        doctor_assignment__assigned_doctor=user,
    )


@doctor_required
@require_POST
def change_status(request, patient_id):
    patient = get_own_patient(request.user, patient_id)

    new_status = request.POST.get("status", "").strip()

    allowed_statuses = [
        Patient.STATUS_WAITING,
        Patient.STATUS_IN_PROGRESS,
        Patient.STATUS_COMPLETED,
    ]

    if new_status not in allowed_statuses:
        messages.error(request, "Invalid patient status selected.")
        return redirect("dashboard")

    if patient.status != new_status:
        patient.status = new_status
        patient.save(update_fields=["status"])

        messages.success(
            request,
            f"{patient.name}'s status updated to {new_status}."
        )
    else:
        messages.info(request, "Patient status is unchanged.")

    return redirect("dashboard")


@doctor_required
def patient_detail(request, patient_id):
    patient = get_own_patient(request.user, patient_id)

    return render(
        request,
        "doctor/patient_detail.html",
        {"patient": patient},
    )


@doctor_required
@require_POST
def examine(request, patient_id):
    patient = get_own_patient(request.user, patient_id)

    if patient.status == Patient.STATUS_COMPLETED:
        messages.error(request, "This consultation is already completed.")
        return redirect("patient_detail", patient_id=patient.pk)

    examination = request.POST.get("examination", "").strip()

    if not examination:
        messages.error(request, "Please enter examination findings.")
        return redirect("patient_detail", patient_id=patient.pk)

    patient.examination = examination

    if patient.status == Patient.STATUS_WAITING:
        patient.status = Patient.STATUS_IN_PROGRESS

    patient.save(update_fields=["examination", "status"])

    messages.success(request, "Examination findings saved successfully.")

    return redirect("patient_detail", patient_id=patient.pk)


@doctor_required
@require_POST
def complete(request, patient_id):
    patient = get_own_patient(request.user, patient_id)

    if patient.status == Patient.STATUS_COMPLETED:
        messages.info(request, "This consultation is already completed.")
    else:
        patient.status = Patient.STATUS_COMPLETED
        patient.save(update_fields=["status"])

        messages.success(request, "Patient consultation completed.")

    return redirect("dashboard")
