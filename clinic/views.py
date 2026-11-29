
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .models import ClinicProfile
from patients.models import Patient


RECEPTIONIST = ClinicProfile.RECEPTIONIST
DOCTOR = ClinicProfile.DOCTOR
ALLOWED_ROLES = {RECEPTIONIST, DOCTOR}


def get_user_role(user):
    if not getattr(user, "is_authenticated", False):
        return None

    try:
        role = user.clinic_profile.role
    except ClinicProfile.DoesNotExist:
        return None

    if role in ALLOWED_ROLES:
        return role

    return None


def _allowed_dashboard_redirect(user, redirect_to):
    role = get_user_role(user)

    if not redirect_to:
        return False

    if role == RECEPTIONIST and redirect_to.startswith(
        reverse("receptionist_dashboard")
    ):
        return True

    if role == DOCTOR and redirect_to.startswith(
        reverse("doctor_dashboard")
    ):
        return True

    return False


def _patient_queue_item(patient):
    if patient.is_emergency:
        priority = "Emergency"
        token_display = "Emergency"
    else:
        priority = "Normal"
        token_display = f"T{patient.token_number:03d}"

    return {
        "token_number": patient.token_number,
        "token_display": token_display,
        "patient_id": patient.patient_code,
        "patient_name": patient.name,
        "priority": priority,
        "queue_status": patient.status,
        "registration_time": patient.registered_at,
        "patient": patient,
    }


def get_receptionist_summary():
    today = timezone.localdate()

    today_patients = Patient.objects.filter(
        registered_at__date=today
    )

    return {
        "patients_registered_today": today_patients.count(),
        "waiting_patients": today_patients.filter(
            status=Patient.STATUS_WAITING
        ).count(),
        "emergency_waiting": today_patients.filter(
            is_emergency=True,
            status=Patient.STATUS_WAITING,
        ).count(),
        "data_available": True,
    }


def get_receptionist_queue():
    today = timezone.localdate()

    patients = Patient.objects.filter(
        registered_at__date=today
    ).select_related(
        "doctor_assignment",
        "doctor_assignment__assigned_doctor",
    ).order_by(
        "-is_emergency",
        "token_number",
        "registered_at",
    )

    return {
        "items": [
            _patient_queue_item(patient)
            for patient in patients[:20]
        ],
        "available": True,
    }


def get_doctor_queue(user):
    today = timezone.localdate()

    patients = Patient.objects.filter(
        registered_at__date=today,
        doctor_assignment__assigned_doctor=user,
    ).order_by(
        "-is_emergency",
        "token_number",
        "registered_at",
    )

    return {
        "items": [
            _patient_queue_item(patient)
            for patient in patients[:20]
        ],
        "available": True,
    }


def redirect_to_login_if_needed(request):
    if request.user.is_authenticated:
        role = get_user_role(request.user)

        if role is None:
            logout(request)
            request.session.flush()

            messages.error(
                request,
                "Your account does not have an approved clinic role."
            )

            return redirect("login")

        if role == RECEPTIONIST:
            return redirect("receptionist_dashboard")

        return redirect("doctor_dashboard")

    return None


def login_view(request):
    redirect_target = (
        request.POST.get("next")
        or request.GET.get("next", "")
    )

    if redirect_target and not url_has_allowed_host_and_scheme(
        redirect_target,
        allowed_hosts={request.get_host()},
    ):
        redirect_target = ""

    if request.user.is_authenticated:
        return redirect_to_login_if_needed(request)

    if request.method == "POST":
        username = (request.POST.get("username") or "").strip()
        password = request.POST.get("password") or ""

        user = authenticate(
            request,
            username=username,
            password=password,
        )

        if user is None:
            messages.error(request, "Invalid username or password.")

            return render(
                request,
                "login.html",
                {"username": username},
            )

        role = get_user_role(user)

        if role is None:
            messages.error(
                request,
                "Your account does not have an approved clinic role."
            )

            return render(
                request,
                "login.html",
                {"username": username},
            )

        login(request, user)

        if redirect_target and _allowed_dashboard_redirect(
            user,
            redirect_target,
        ):
            return redirect(redirect_target)

        if role == RECEPTIONIST:
            return redirect("receptionist_dashboard")

        return redirect("doctor_dashboard")

    return render(request, "login.html")


@login_required(login_url="login")
def receptionist_dashboard(request):
    role = get_user_role(request.user)

    if role != RECEPTIONIST:
        messages.error(
            request,
            "You do not have permission to access this page."
        )
        return redirect("login")

    summary = get_receptionist_summary()
    queue = get_receptionist_queue()

    context = {
        "user": request.user,
        "summary": summary,
        "queue": queue,
    }

    return render(
        request,
        "receptionist_dashboard.html",
        context,
    )


@login_required(login_url="login")
def doctor_dashboard(request):
    role = get_user_role(request.user)

    if role != DOCTOR:
        messages.error(
            request,
            "You do not have permission to access this page."
        )
        return redirect("login")

    queue = get_doctor_queue(request.user)

    next_patient = next(
        (
            item["patient"]
            for item in queue["items"]
            if item["queue_status"] == Patient.STATUS_WAITING
        ),
        None,
    )

    context = {
        "user": request.user,
        "queue": queue,
        "next_patient": next_patient,
    }

    return render(
        request,
        "doctor_dashboard.html",
        context,
    )


@require_POST
@login_required(login_url="login")
def logout_view(request):
    logout(request)
    return redirect("login")
