# Clinic Management System

A Django-based clinic workflow project for receptionist and doctor roles.

## Current project modules

- Receptionist login and dashboard
- Patient registration, payments, and doctor assignment
- Doctor consultation, examination notes, prescriptions, and visit history
- Emergency-first ordering in the doctor consultation module

## Requirements

- Python 3.14
- Django 6.1.2
- SQLite for local development; PostgreSQL is supported for production

## Run locally

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Open http://127.0.0.1:8000/ and use the login page.

## Run tests

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

## Database and production configuration

Local development uses `db.sqlite3` unless `DATABASE_URL` is set. Copy
`.env.example` to `.env` and set a private `DJANGO_SECRET_KEY`; `.env` is ignored
by Git. The real `.env` and database file are not changed by PostgreSQL setup.

Production requires these environment variables:

- `DJANGO_ENV=production`
- `DJANGO_SECRET_KEY` (a new, private Django secret; do not reuse the local key)
- `DJANGO_DEBUG=False` (production settings force `DEBUG=False`)
- `DJANGO_ALLOWED_HOSTS` (comma-separated hostnames, without schemes)
- `DJANGO_CSRF_TRUSTED_ORIGINS` (comma-separated full origins, including `https://`)
- `DATABASE_URL` (the PostgreSQL connection URL supplied by the hosting provider)

Production enables HTTPS redirects, secure session/CSRF cookies, HSTS, and
WhiteNoise static-file serving. `DJANGO_SECURE_HSTS_SECONDS` can be set to
`0` temporarily during HTTPS validation; its production default is one year.
HSTS for all subdomains and browser preload are intentionally left disabled
until ownership and HTTPS support for every subdomain have been confirmed.
The deployment start command should run `python manage.py migrate --noinput`
and `python manage.py collectstatic --noinput` before starting
`gunicorn config.wsgi:application`.

## SQLite-to-PostgreSQL transfer (run only after PostgreSQL exists)

Do not run the transfer until the new PostgreSQL database is available. The
commands below preserve serialized primary keys and Django password hashes;
they never reset or recreate accounts. Keep the fixture private: it contains
patient data and password hashes. Do not commit or upload it to a public service.

1. Stop application writes and confirm a verified backup of `db.sqlite3` exists.
   The transfer source must be the current SQLite database, with `DATABASE_URL`
   unset in that shell.
2. From the project root, export the SQLite database to a local, ignored folder:

   ```powershell
   New-Item -ItemType Directory -Force migration-data
   python manage.py dumpdata --all --natural-foreign --exclude contenttypes --exclude auth.permission --exclude sessions --indent 2 --output migration-data/clinic-data.fixture.json
   ```

   Do not add `--natural-primary`; retaining the fixture primary keys preserves
   patient codes and foreign-key identities. Keep the fixture until verification
   is complete, then store or securely remove it according to clinic policy.
3. Configure the PostgreSQL connection using the provider's private
   `DATABASE_URL`, and set the production variables listed above. Apply schema
   migrations to the new, empty database:

   ```powershell
   python manage.py migrate --noinput
   ```

   Before loading, verify that the target has no application data (in
   particular, no users, clinic profiles, patients, payments, or assignments).
   Run this fixture-aware preflight after migrations and before loading; it exits
   unsuccessfully if any non-system Django model table already contains rows:

   ```powershell
   python scripts/verify_data_transfer.py migration-data/clinic-data.fixture.json --preflight
   ```

   Do not load into a database that already contains clinic data: fixture loading
   can overwrite rows with matching primary keys.
4. Load the fixture exactly once:

   ```powershell
   python manage.py loaddata migration-data/clinic-data.fixture.json
   ```

5. With `DATABASE_URL` still pointing at PostgreSQL, verify the imported model
   counts, all serialized primary keys, account fields/password hashes, clinic
   roles/types, Django group/permission relationships, and database
   foreign-key constraints:

   ```powershell
   python scripts/verify_data_transfer.py migration-data/clinic-data.fixture.json
   ```

   The verifier does not print passwords or hashes and exits unsuccessfully if
   counts, keys, account data, permissions, profiles, or relationships differ.
   Keep the SQLite database unchanged until these checks and application-level
   smoke tests pass. Do not rerun `loaddata` on a populated target. If preflight
   fails or loading is interrupted, stop and investigate; do not drop, truncate,
   or overwrite the target without a verified backup and explicit approval.

`clinic_data.json` is a separate legacy JSON data store used by
`doctor_module.py`; Django fixtures do not include it. This setup leaves that
file untouched. It currently contains four waiting records and no visit or
prescription history; importing those separately would require an explicit
mapping to the Django models.
