 Clinic Management System

A web-based Clinic Management System developed using Python and Django to manage daily clinic operations through receptionist and doctor dashboards.

Features

- Shared login and role-based dashboards.
- Receptionist and doctor access.
- Patient registration and unique patient codes.
- Daily patient registration limit of 50.
- Patient payment management.
- Main Doctor and Substitute Doctor assignment.
- Daily sequential token generation for normal patients.
- Emergency patients receive priority in the queue.
- Doctor consultation queue.
- Patient consultation status management.
- Examination findings recorded by doctors.
- Handwritten prescriptions.

Technologies Used

- Python 3.14
- Django 6.1.2
- Django Templates
- HTML and CSS
- PostgreSQL for production
- Gunicorn
- Git and GitHub
- GitHub Actions
- Railway

 Database Models
- User
- ClinicProfile
- Patient
- Payment
- DoctorAssignment

The Patient model is shared between receptionist and doctor workflows.

Requirements

- Python 3.14
- pip
- Git

 Run Locally

Create a virtual environment:
```bash
python -m venv .venv
```

Activate the virtual environment on Windows PowerShell:
```powershell
.venv\Scripts\Activate.ps1
```

Install dependencies:
```bash
python -m pip install -r requirements.txt
```

Configure environment variables by copying `.env.example` to `.env` and setting a private Django secret key.

Apply database migrations:
```bash
python manage.py migrate
```

Start the development server:
```bash
python manage.py runserver
```

Testing

Run Django system checks:
```bash
python manage.py check
```

Check migration consistency:
```bash
python manage.py makemigrations --check --dry-run
```

Run automated tests:
```bash
python manage.py test
```

 Database Configuration

The project uses SQLite by default for local development.
PostgreSQL is used for production through the `DATABASE_URL` environment variable.
The project uses environment variables for configuration, including:

- `DJANGO_SECRET_KEY`
- `DJANGO_DEBUG`
- `DJANGO_ALLOWED_HOSTS`
- `DJANGO_CSRF_TRUSTED_ORIGINS`
- `DATABASE_URL`
- `DJANGO_ENV`

The `.env` file contains private configuration and should not be committed to GitHub.

 GitHub and Continuous Integration

GitHub is used for version control and team collaboration.
The `development` branch is used for ongoing development and integration.
GitHub Actions runs automated checks on pushes and pull requests targeting the `development` branch.
The CI workflow includes:

- Installing project dependencies.
- Running Django system checks.
- Checking migration consistency.
- Applying database migrations.
- Running automated tests.

 Deployment

The application is deployed on Railway with PostgreSQL as the production database.
Railway is connected to the GitHub `development` branch and manages application deployment.
GitHub Actions handles continuous integration, while Railway manages deployment.

Team Collaboration

The project uses GitHub branches, commits, issues, and pull requests for team collaboration.
Team members work on assigned tasks in their respective branches and integrate changes through pull requests.

 Project Scope
 
The system is designed for small-clinic operations.
Its scope includes patient registration, payment management, doctor assignment, emergency queue priority, and doctor consultations.

Prescription writing remains handwritten. Digital prescription generation and hospital management features are not included in the current scope.
