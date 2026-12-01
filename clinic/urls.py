
from django.urls import path

from . import views
from doctor import views as doctor_views

urlpatterns = [
    path('', views.login_view, name='home'),

    path('login/', views.login_view, name='login'),

    path(
        'receptionist-dashboard/',
        views.receptionist_dashboard,
        name='receptionist_dashboard',
    ),

    path(
        'doctor-dashboard/',
        doctor_views.dashboard,
        name='doctor_dashboard',
    ),

    path('logout/', views.logout_view, name='logout'),
]
