"""Gera codigos BB/SId para vendas e servicos ja existentes e alinha a etapa do pipeline."""

from django.db import migrations
from django.utils import timezone


def forwards(apps, schema_editor):
    CodeSequence = apps.get_model("crm", "CodeSequence")
    ClientContract = apps.get_model("governance", "ClientContract")
    ContractServiceLine = apps.get_model("governance", "ContractServiceLine")

    project_seq, _ = CodeSequence.objects.get_or_create(key="project")
    sid_seq, _ = CodeSequence.objects.get_or_create(key="sid")

    for contract in ClientContract.objects.order_by("created_at"):
        changed = []
        if not contract.project_code:
            project_seq.value += 1
            day = timezone.localdate(contract.created_at)
            contract.project_code = f"BB-{day:%Y-%m-%d}-{project_seq.value:05d}"
            changed.append("project_code")
        if contract.status in ("active", "closed") and contract.pipeline_stage != "signed":
            contract.pipeline_stage = "signed"
            changed.append("pipeline_stage")
        elif contract.status == "submitted" and contract.pipeline_stage == "prospecting":
            contract.pipeline_stage = "proposal"
            changed.append("pipeline_stage")
        if changed:
            contract.save(update_fields=changed)

    for line in ContractServiceLine.objects.filter(sid_code__isnull=True).order_by("created_at"):
        sid_seq.value += 1
        line.sid_code = f"SId-{sid_seq.value:05d}"
        line.save(update_fields=["sid_code"])

    project_seq.save(update_fields=["value"])
    sid_seq.save(update_fields=["value"])


class Migration(migrations.Migration):
    dependencies = [
        ("crm", "0001_initial"),
        ("governance", "0040_clientcontract_auth_method_and_more"),
    ]

    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]
