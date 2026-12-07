# 1. Project Title

# Clinic Management System


![Python](https://img.shields.io/badge/Python-3.14-3776AB?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-6.1.2-092E20?logo=django&logoColor=white)
![HTML5](https://img.shields.io/badge/HTML5-Templates-E34F26?logo=html5&logoColor=white)
![CSS3](https://img.shields.io/badge/CSS3-Styles-1572B6?logo=css3&logoColor=white)
![Git](https://img.shields.io/badge/Git-Version_Control-F05032?logo=git&logoColor=white)
![GitHub](https://img.shields.io/badge/GitHub-Repository-181717?logo=github&logoColor=white)
![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-CI-2088FF?logo=githubactions&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Production_Database-4169E1?logo=postgresql&logoColor=white)
![Railway](https://img.shields.io/badge/Railway-Deployment-0B0D0E?logo=railway&logoColor=white)

# 2. Project Description

A Django-based web application designed to manage the daily operations of a small outpatient clinic. It supports receptionist activities, patient registration, queue management, payment records, doctor assignments, and consultation workflows.

# 3. Live Application

https://clinic-management-system-production-99c498a8.up.railway.app

# 4. Technology Stack

- Programming Language: Python 3.14
- Web Framework: Django 6.1.2
- Frontend: Django Templates, HTML, CSS
- Production Database: PostgreSQL
- Application Server: Gunicorn
- Version Control: Git and GitHub
- Continuous Integration: GitHub Actions
- Deployment Platform: Railway

# 5. Main Features

### Receptionist
- Secure login and dashboard.
- Patient registration and record management.
- Permanent patient identification codes.
- Daily queue token generation.
- Emergency patient prioritization.
- Payment recording and payment status management.
- Assignment to the main or substitute doctor.

### Doctor
- Secure doctor login and dashboard.
- View assigned patients.
- Access patient details.
- Manage patient queue statuses.
- Record consultation and examination information.
- Mark consultations as completed.

### Patient and Queue Management
- Permanent patient identification codes.
- Daily queue tokens that restart for each clinic date.
- Emergency patients receive priority.
- Maximum of 50 normal patient registrations per day.
- Queue statuses: Waiting, In Progress, and Completed.

# 6. Project Configuration 

## Project Configuration 

- `config/settings.py` — active Django settings.
- `config/urls.py` — root URL configuration.
- `config/wsgi.py` — active WSGI configuration.
- `clinic/` — clinic operations and receptionist workflows.
- `patients/` — patient registration, records, payments, and assignments.
- `doctor/` — doctor dashboard and consultation workflows.
- `clinic_web/wsgi.py` — production WSGI entry point used by Railway.


# 7. Project Structure

```text
clinic-management-system/
│
├── .github/
├── clinic/
├── config/
├── clinic_web/
├── doctor/
├── patients/
├── scripts/
│
├── .env.example
├── .gitignore
├── manage.py
├── README.md
└── requirements.txt
```

# 8. How the Patient Module Works

Cover:

- Patient registration by the receptionist.
- Patient information and record creation.
- Generation of a permanent patient identification code.
- Normal and emergency patient registration.
- Daily registration limit.
- Payment record handling.
- Doctor assignment.
- How registered patients enter the queue.

# 9. How the Doctor Module Works

Cover:

- Doctor login.
- Doctor dashboard.
- Assigned patient list.
- Patient details.
- Queue status management.
- Consultation and examination workflow.
- Completion of a consultation.


# 10. Token and Queue Management System

Cover:

- Daily queue token generation.
- Sequential token examples such as T001, T002, and T003.
- Token numbering restarts for each clinic date.
- The token is stored with its associated date.
- Emergency patients receive priority over normal patients.
- Normal patients follow the daily queue.
- Doctor-specific patient assignment and queue handling.
- Queue status progression: Waiting, In Progress, Completed.

## 11. Why Permanent Patient Codes and Queue Tokens Are Separate

The system uses two separate identifiers for patient identification and daily queue management:

- **Permanent Patient Code (`PAT-######`):** Uniquely identifies a patient's record and remains the same across clinic visits.
- **Daily Queue Token (`T001`, `T002`):** Determines a patient's position in a specific day's queue and is generated again on subsequent visits.
- **Date Association:** Each normal queue token is linked to its clinic date, and numbering restarts daily.
- **Emergency Patients:** Receive queue priority without being assigned a normal daily token.
- 

## 12. Token.

Token functionality is implemented within the existing application files; there is no separate token app.

| File | Responsibility |
|---|---|
| `patients/views.py` | Generates daily tokens during patient registration and handles emergency registration. |
| `patients/models.py` | Defines token fields, permanent patient codes, and daily token uniqueness. |
| `clinic/views.py` | Handles receptionist queue display and emergency-first ordering. |
| `doctor/views.py` | Manages doctor queue ordering and patient status updates. |

## 13. How Project Configuration Works

The project uses `config` as its active Django configuration package, while `clinic_web` provides the Railway WSGI entry point.

- **`config/settings.py`** — Defines active settings, installed applications, database configuration, and middleware.
- **`config/urls.py`** — Connects URL routes to the clinic, patient, and doctor modules.
- **`config/wsgi.py`** — Provides the WSGI application using `config.settings`.
- **`clinic_web/wsgi.py`** — Provides the WSGI entry point used by Railway.
- **Active Applications** — `clinic`, `patients`, and `doctor` handle their respective application functionality.

Railway uses `clinic_web.wsgi:application` with `DJANGO_SETTINGS_MODULE` to load the active Django settings.

## 14. Installation Prerequisites

- Python 3.14
- Git
- PostgreSQL
- pip
- Visual Studio Code or another code editor

## 15. Installation and Setup

### Step 1: Clone the Repository

```bash
git clone https://github.com/alishbasiddiqui/clinic-management-system.git
cd clinic-management-system
```

### Step 2: Create a Virtual Environment

**Windows PowerShell**

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Database

```bash
python manage.py 
```

### Step 5: Run the Application

```bash
python manage.py runserver
```

# 16. Open in Browser

**Live production application:**
https://clinic-management-system-production-99c498a8.up.railway.app

# 17. Application Workflow

1. The receptionist logs into the system and accesses the dashboard.
2. The receptionist registers a patient as **Normal** or **Emergency** and selects the doctor.
3. The system creates the patient record and generates a daily token for normal patients; emergency patients receive priority without a normal token.
4. The system records payment information and creates the doctor assignment during registration.
5. The assigned doctor views the patient in their queue and manages the consultation.
6. The doctor records examination findings and updates the patient status from **Waiting** to **In Progress** and finally **Completed**.
   
## 18. Database

The Clinic Management System uses **PostgreSQL** as its production database. Django models define and manage the application's structured data, ensuring consistent storage and retrieval of clinic records.

**Main Data Managed:**
- **Clinic User Profiles:** Store role-based information for receptionists and doctors.
- **Patient Records:** Maintain patient details and registration information.
- **Doctor Assignments:** Manage the assignment of patients to doctors.
- **Payment Records:** Store payment amounts, methods, statuses, and dates.

# 19. Continuous Integration

The project uses **GitHub Actions** to automatically validate code changes through a CI workflow. The workflow is triggered by pushes and pull requests targeting the `development` branch.

**Automated CI Checks:**
- **Django System Check:** Verifies the project's configuration for potential issues.
- **Migration Consistency Check:** Checks whether model changes require new migrations.
- **Database Migrations:** Applies available migrations to verify database setup.
- **Automated Tests:** Runs the project's test suite to check application functionality.

**Deployment Note:** GitHub Actions is responsible for Continuous Integration (CI) checks only. Application deployment is managed separately through **Railway**.

# 20. Deployment

The Clinic Management System is deployed on **Railway**, which provides the cloud environment for running the Django application. The deployment uses the following WSGI entry point and settings configuration:

- **Deployment Platform:** Railway
- **WSGI Application Entry Point:** `clinic_web.wsgi:application`
- **Django Settings Module:** `config.settings`
- **Application Server:** Gunicorn

Do not change or suggest changing deployment settings.

# 21. Project Scope

The Clinic Management System is designed specifically to support the daily operations of a small clinic. It provides a centralized platform for patient registration, patient record management, and daily queue handling. The system also manages emergency patient prioritization, receptionist activities, payment records, and doctor assignments. Doctors can access their assigned patients and manage consultation workflows through their respective dashboards. Its main purpose is to improve the organization, accuracy, and efficiency of routine clinic operations. The system is not intended for hospital management and does not cover inpatient admissions, wards, or bed management.

# 22. Contributors

Use this exact contributor list:

- **Alishba Siddiqui** —  Manage All Function
- **Haiqa Ali** — Contributor
- **Faiqa Farooq** — Contributor
- **Bisma Ajmal** — Contributor

