"""Vendas ja confirmadas (status active) sem assinatura saem das etapas iniciais.

Mesma regra do confirm: vai para "review" (Revisao pre-assinatura); "signed" so com signed_at.
Nao gera cobrancas retroativas: para isso use "Gerar cobrancas" na aba Minuta.
"""

from django.db import migrations


def forwards(apps, schema_editor):
    ClientContract = apps.get_model("governance", "ClientContract")
    ClientContract.objects.filter(
        status="active",
        signed_at__isnull=True,
        pipeline_stage__in=["prospecting", "proposal"],
    ).update(pipeline_stage="review")


class Migration(migrations.Migration):
    dependencies = [
        ("crm", "0002_backfill_codes"),
        ("governance", "0040_clientcontract_auth_method_and_more"),
    ]

    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]
