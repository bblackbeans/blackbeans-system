from io import StringIO

import pytest
from django.core.management import call_command


@pytest.mark.django_db
def test_no_missing_migrations():
    """Falha se algum model mudou sem migration (equivale a makemigrations --check)."""
    out = StringIO()
    try:
        call_command("makemigrations", "--check", "--dry-run", stdout=out, stderr=out)
    except SystemExit as exc:  # --check sai com codigo 1 quando ha mudancas
        pytest.fail(f"Migrations pendentes:\n{out.getvalue()} (exit {exc.code})")
