import json
import sys
from collections import defaultdict
from pathlib import Path

import django

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def _related_primary_key(field, reference):
    related_model = field.remote_field.model
    manager = related_model._default_manager.db_manager("default")
    if isinstance(reference, list):
        return manager.get_by_natural_key(*reference).pk
    return manager.get(pk=reference).pk


def main():
    if len(sys.argv) not in {2, 3} or (
        len(sys.argv) == 3 and sys.argv[2] != "--preflight"
    ):
        raise SystemExit(
            "Usage: python scripts/verify_data_transfer.py "
            "<fixture-file> [--preflight]"
        )
    preflight = len(sys.argv) == 3

    fixture_path = Path(sys.argv[1])
    if not fixture_path.is_file():
        raise SystemExit("The fixture file does not exist.")

    django.setup()

    from django.apps import apps
    from django.contrib.auth import get_user_model
    from django.core import serializers
    from django.db import connections

    connection = connections["default"]
    if connection.vendor != "postgresql":
        raise SystemExit(
            "Verification must run with DATABASE_URL pointing to PostgreSQL."
        )

    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    if not isinstance(fixture, list):
        raise SystemExit("The fixture must contain a JSON list.")

    excluded_models = {
        "contenttypes.contenttype",
        "auth.permission",
        "sessions.session",
    }

    if preflight:
        nonempty_models = []
        for model in apps.get_models():
            if model._meta.label_lower in excluded_models:
                continue
            row_count = model._base_manager.using("default").count()
            if row_count:
                nonempty_models.append(
                    f"{model._meta.label_lower}: {row_count} rows"
                )
        if nonempty_models:
            print("Target is not empty; do not load the fixture:")
            for model in nonempty_models:
                print(f"FAIL: {model}")
            raise SystemExit(1)
        print(
            "Target data tables are empty; it is safe to load the fixture."
        )
        return

    entries_by_model = defaultdict(list)
    for entry in fixture:
        entries_by_model[entry["model"]].append(entry)

    failures = []
    checked_rows = 0
    checked_models = 0
    user_entries = {
        entry["fields"]["username"]: entry
        for entry in entries_by_model.get("auth.user", [])
    }

    for model in sorted(
        apps.get_models(),
        key=lambda installed_model: installed_model._meta.label_lower,
    ):
        model_label = model._meta.label_lower
        if model_label in excluded_models:
            continue

        entries = entries_by_model.get(model_label, [])
        manager = model._base_manager.using("default")
        checked_models += 1
        checked_rows += len(entries)
        actual_count = manager.count()
        if actual_count != len(entries):
            failures.append(
                f"{model_label}: fixture has {len(entries)} rows, "
                f"PostgreSQL has {actual_count}"
            )

        missing_primary_keys = sum(
            1
            for entry in entries
            if entry.get("pk") is None
            or not manager.filter(pk=entry["pk"]).exists()
        )
        if missing_primary_keys:
            failures.append(
                f"{model_label}: {missing_primary_keys} fixture primary "
                "keys are missing"
            )

        for entry in entries:
            if entry.get("pk") is None:
                continue
            instance = manager.filter(pk=entry["pk"]).first()
            if instance is None:
                continue

            for field in model._meta.many_to_many:
                references = entry["fields"].get(field.name, [])
                expected_related_pks = {
                    _related_primary_key(field, reference)
                    for reference in references
                }
                actual_related_pks = set(
                    getattr(instance, field.name).values_list("pk", flat=True)
                )
                if expected_related_pks != actual_related_pks:
                    failures.append(
                        f"{model_label}.{field.name}: "
                        "many-to-many relationships differ"
                    )

    User = get_user_model()
    required_usernames = (
        "receptionist",
        "main_doctor",
        "substitute_doctor",
    )
    accounts_match = True
    user_many_to_many_fields = {
        field.name for field in User._meta.many_to_many
    }
    for username in required_usernames:
        fixture_user = user_entries.get(username)
        if fixture_user is None:
            accounts_match = False
            failures.append(f"Fixture is missing account {username}.")
            continue

        try:
            database_user = User._base_manager.using("default").get(
                username=username
            )
        except User.DoesNotExist:
            accounts_match = False
            failures.append(f"PostgreSQL is missing account {username}.")
            continue

        actual_user_fields = json.loads(
            serializers.serialize(
                "json",
                [database_user],
                use_natural_foreign_keys=True,
            )
        )[0]["fields"]
        for field_name, expected_value in fixture_user["fields"].items():
            if field_name in user_many_to_many_fields:
                continue
            if actual_user_fields.get(field_name) != expected_value:
                accounts_match = False
                failures.append(
                    f"Account data or password hash differs for {username}."
                )
                break

    clinic_profile_model = apps.get_model("clinic", "ClinicProfile")
    profile_entries = entries_by_model.get("clinic.clinicprofile", [])
    fixture_usernames_by_pk = {
        str(entry["pk"]): entry["fields"]["username"]
        for entry in entries_by_model.get("auth.user", [])
    }
    expected_profiles = {}
    for entry in profile_entries:
        user_reference = entry["fields"]["user"]
        if isinstance(user_reference, list):
            username = user_reference[0]
        else:
            username = fixture_usernames_by_pk.get(str(user_reference))
        if username:
            expected_profiles[username] = entry["fields"]

    profiles_match = True
    for username in required_usernames:
        expected_profile = expected_profiles.get(username)
        if expected_profile is None:
            profiles_match = False
            failures.append(f"Fixture is missing the profile for {username}.")
            continue

        try:
            profile = clinic_profile_model.objects.using("default").get(
                user__username=username
            )
        except clinic_profile_model.DoesNotExist:
            profiles_match = False
            failures.append(f"PostgreSQL is missing the profile for {username}.")
            continue

        if (
            profile.role != expected_profile["role"]
            or profile.doctor_type != expected_profile["doctor_type"]
        ):
            profiles_match = False
            failures.append(f"Clinic profile differs for account {username}.")

    connection.check_constraints()

    print(f"Fixture rows checked: {checked_rows}")
    print(f"Models checked: {checked_models}")
    print(f"Requested account fields and password hashes match: {accounts_match}")
    print(f"Requested clinic profiles match: {profiles_match}")
    print("PostgreSQL foreign-key constraints: valid")
    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        raise SystemExit(1)

    print("Data-transfer verification passed.")


if __name__ == "__main__":
    import os

    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    main()
