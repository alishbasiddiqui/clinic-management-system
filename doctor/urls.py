
from django.urls import path
from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),

    path(
        "patient/<int:patient_id>/status/",
        views.change_status,
        name="change_patient_status",
    ),

    path(
        "patient/<int:patient_id>/",
        views.patient_detail,
        name="patient_detail",
    ),

    path(
        "patient/<int:patient_id>/examine/",
        views.examine,
        name="examine",
    ),

    path(
        "patient/<int:patient_id>/complete/",
        views.complete,
        name="complete",
    ),
]
