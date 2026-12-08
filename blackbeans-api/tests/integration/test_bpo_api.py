from __future__ import annotations

import pytest
from django.conf import settings
from rest_framework.test import APIClient

from blackbeans_api.clients.tests.factories import ClientFactory
from blackbeans_api.governance.models import Portfolio
from blackbeans_api.governance.models import Workspace
from blackbeans_api.users.tests.factories import UserFactory

pytestmark = pytest.mark.django_db

STRONG_PASSWORD = "Str0ng!PassWord#1"


@pytest.fixture
def admin_client():
    admin = UserFactory.create(password=STRONG_PASSWORD, is_staff=True, is_active=True, is_superuser=True)
    client = APIClient()
    client.force_authenticate(user=admin)
    return client


@pytest.fixture
def producao_workspace():
    name = getattr(settings, "WORKSPACE_PRODUCAO_NAME", "Produção")
    return Workspace.objects.create(name=name)


def test_service_catalog_crud(admin_client):
    create = admin_client.post(
        "/api/v1/services",
        {"name": "Servico QA", "description": "Teste", "is_active": True, "display_order": 999},
        format="json",
    )
    assert create.status_code == 201
    service_id = create.data["data"]["service"]["id"]

    listing = admin_client.get("/api/v1/services")
    assert listing.status_code == 200
    assert any(item["id"] == service_id for item in listing.data["data"]["services"])

    patch = admin_client.patch(f"/api/v1/services/{service_id}", {"is_active": False}, format="json")
    assert patch.status_code == 200
    assert patch.data["data"]["service"]["is_active"] is False

    delete = admin_client.delete(f"/api/v1/services/{service_id}")
    assert delete.status_code == 200
    assert delete.data["data"]["deleted"] is True


def test_contract_confirm_creates_portfolio_under_producao(admin_client, producao_workspace):
    client = ClientFactory.create(
        name="Cliente Contrato",
        cnpj="54321678000195",
        contact_name="Contato",
        financial_emails="fin@cliente.local",
    )
    service_resp = admin_client.post(
        "/api/v1/services",
        {"name": "Social Media QA", "description": "Teste", "is_active": True, "display_order": 50},
        format="json",
    )
    assert service_resp.status_code == 201
    service_id = service_resp.data["data"]["service"]["id"]

    contract_resp = admin_client.post(
        "/api/v1/contracts",
        {
            "client": str(client.pk),
            "emits_invoice": True,
            "has_iss_retention": True,
            "has_inss_retention": False,
            "payment_method": "pix",
            "status": "submitted",
            "service_lines": [
                {
                    "service": service_id,
                    "service_type": "recurring",
                    "recurrence": "monthly",
                    "amount": "1800.00",
                    "starts_on": "2026-06-01",
                    "ends_on": "2026-12-01",
                    "notes": "Plano mensal",
                },
            ],
        },
        format="json",
    )
    assert contract_resp.status_code == 201
    contract_id = contract_resp.data["data"]["contract"]["id"]

    confirm = admin_client.post(f"/api/v1/contracts/{contract_id}/confirm", {}, format="json")
    assert confirm.status_code == 200
    assert confirm.data["data"]["contract"]["status"] == "active"
    assert confirm.data["data"]["workspace_id"] == str(producao_workspace.pk)
    assert len(confirm.data["data"]["projects_created"]) == 1

    portfolio = Portfolio.objects.get(pk=confirm.data["data"]["portfolio_id"])
    assert portfolio.workspace_id == producao_workspace.pk
    assert portfolio.name == client.name

    cancel = admin_client.post(f"/api/v1/contracts/{contract_id}/cancel", {}, format="json")
    assert cancel.status_code == 200
    assert cancel.data["data"]["contract"]["status"] == "cancelled"

    reactivate = admin_client.post(f"/api/v1/contracts/{contract_id}/reactivate", {}, format="json")
    assert reactivate.status_code == 200
    assert reactivate.data["data"]["contract"]["status"] == "active"


def test_contract_confirm_creates_producao_workspace_when_missing(admin_client):
    client = ClientFactory.create(
        name="Cliente Sem WS",
        cnpj="99888777000166",
        contact_name="Contato",
        financial_emails="fin@semws.local",
    )
    service_resp = admin_client.post(
        "/api/v1/services",
        {"name": "Servico Sem WS", "description": "Teste", "is_active": True, "display_order": 52},
        format="json",
    )
    assert service_resp.status_code == 201
    service_id = service_resp.data["data"]["service"]["id"]

    contract_resp = admin_client.post(
        "/api/v1/contracts",
        {
            "client": str(client.pk),
            "payment_method": "boleto",
            "status": "submitted",
            "service_lines": [
                {"service": service_id, "service_type": "one_off", "amount": "100.00"},
            ],
        },
        format="json",
    )
    assert contract_resp.status_code == 201
    contract_id = contract_resp.data["data"]["contract"]["id"]

    assert not Workspace.objects.exists()
    confirm = admin_client.post(f"/api/v1/contracts/{contract_id}/confirm", {}, format="json")
    assert confirm.status_code == 200
    workspace = Workspace.objects.get(pk=confirm.data["data"]["workspace_id"])
    assert workspace.name == getattr(settings, "WORKSPACE_PRODUCAO_NAME", "Produção")

    # Reconfirmar reaproveita o mesmo workspace (nao cria outro).
    again = admin_client.post(f"/api/v1/contracts/{contract_id}/confirm", {}, format="json")
    assert again.status_code == 200
    assert again.data["data"]["workspace_id"] == str(workspace.pk)
    assert Workspace.objects.count() == 1


def test_contract_confirm_matches_producao_without_accent(admin_client):
    existing = Workspace.objects.create(name="PRODUCAO")
    client = ClientFactory.create(name="Cliente Acento", cnpj="11222333000181")
    service = admin_client.post(
        "/api/v1/services",
        {"name": "Servico Acento", "is_active": True, "display_order": 53},
        format="json",
    ).data["data"]["service"]["id"]
    contract_id = admin_client.post(
        "/api/v1/contracts",
        {
            "client": str(client.pk),
            "payment_method": "boleto",
            "status": "submitted",
            "service_lines": [{"service": service, "service_type": "one_off", "amount": "100.00"}],
        },
        format="json",
    ).data["data"]["contract"]["id"]
    confirm = admin_client.post(f"/api/v1/contracts/{contract_id}/confirm", {}, format="json")
    assert confirm.status_code == 200
    assert confirm.data["data"]["workspace_id"] == str(existing.pk)
    assert Workspace.objects.count() == 1


def test_contract_reactivate_submitted_after_cancel(admin_client):
    client = ClientFactory.create(
        name="Cliente Reativar",
        cnpj="11222333000181",
        contact_name="Contato",
        financial_emails="fin@reativar.local",
    )
    service_resp = admin_client.post(
        "/api/v1/services",
        {"name": "Servico Reativar", "description": "Teste", "is_active": True, "display_order": 51},
        format="json",
    )
    assert service_resp.status_code == 201
    service_id = service_resp.data["data"]["service"]["id"]

    contract_resp = admin_client.post(
        "/api/v1/contracts",
        {
            "client": str(client.pk),
            "payment_method": "boleto",
            "status": "submitted",
            "service_lines": [
                {"service": service_id, "service_type": "one_off", "amount": "500.00"},
            ],
        },
        format="json",
    )
    assert contract_resp.status_code == 201
    contract_id = contract_resp.data["data"]["contract"]["id"]

    cancel = admin_client.post(f"/api/v1/contracts/{contract_id}/cancel", {}, format="json")
    assert cancel.status_code == 200

    reactivate = admin_client.post(f"/api/v1/contracts/{contract_id}/reactivate", {}, format="json")
    assert reactivate.status_code == 200
    assert reactivate.data["data"]["contract"]["status"] == "submitted"


def test_linking_workspace_owned_by_other_client_requires_confirmation(admin_client):
    alpha = ClientFactory.create(name="Cliente Alpha", cnpj="10111222000133")
    novo = ClientFactory.create(name="Cliente Teste QA", cnpj="20222333000144")
    workspace = Workspace.objects.create(name="Workspace Alpha", client=alpha)

    blocked = admin_client.patch(f"/api/v1/workspaces/{workspace.pk}", {"client_id": str(novo.pk)}, format="json")
    assert blocked.status_code == 409
    assert blocked.data["error"]["code"] == "workspace_has_other_client"
    assert blocked.data["error"]["details"]["current_client_name"] == "Cliente Alpha"
    workspace.refresh_from_db()
    assert workspace.client_id == alpha.pk

    # Mesmo cliente, desvincular e area livre continuam sem confirmacao.
    same = admin_client.patch(f"/api/v1/workspaces/{workspace.pk}", {"client_id": str(alpha.pk)}, format="json")
    assert same.status_code == 200
    free = Workspace.objects.create(name="Workspace Livre")
    linked = admin_client.patch(f"/api/v1/workspaces/{free.pk}", {"client_id": str(novo.pk)}, format="json")
    assert linked.status_code == 200

    moved = admin_client.patch(
        f"/api/v1/workspaces/{workspace.pk}",
        {"client_id": str(novo.pk), "replace_client": True},
        format="json",
    )
    assert moved.status_code == 200
    workspace.refresh_from_db()
    assert workspace.client_id == novo.pk

    unlinked = admin_client.patch(f"/api/v1/workspaces/{workspace.pk}", {"client_id": None}, format="json")
    assert unlinked.status_code == 200


def test_confirm_generates_one_receivable_per_installment_and_moves_stage(admin_client):
    from blackbeans_api.crm.models import Receivable

    client = ClientFactory.create(name="Cliente Recorrente", cnpj="30333444000155")
    service = admin_client.post(
        "/api/v1/services",
        {"name": "Social Recorrente", "is_active": True, "display_order": 60},
        format="json",
    ).data["data"]["service"]["id"]
    contract_id = admin_client.post(
        "/api/v1/contracts",
        {
            "client": str(client.pk),
            "payment_method": "boleto",
            "status": "submitted",
            "service_lines": [
                {
                    "service": service,
                    "service_type": "recurring",
                    "recurrence": "monthly",
                    "amount": "1500.00",
                    "starts_on": "2026-12-15",
                    "ends_on": "2027-06-15",
                    "first_due_date": "2026-12-15",
                },
                {"service": service, "service_type": "one_off", "amount": "800.00", "first_due_date": "2027-01-10"},
            ],
        },
        format="json",
    ).data["data"]["contract"]["id"]

    confirm = admin_client.post(f"/api/v1/contracts/{contract_id}/confirm", {}, format="json")
    assert confirm.status_code == 200
    contract = confirm.data["data"]["contract"]
    assert contract["status"] == "active"
    assert contract["pipeline_stage"] == "review"
    assert contract.get("signed_at") is None
    assert confirm.data["data"]["receivables_created"] == 8

    recurring = Receivable.objects.filter(contract_id=contract_id, amount="1500.00").order_by("due_date")
    assert [r.due_date.isoformat() for r in recurring] == [
        "2026-12-15",
        "2027-01-15",
        "2027-02-15",
        "2027-03-15",
        "2027-04-15",
        "2027-05-15",
        "2027-06-15",
    ]
    one_off = Receivable.objects.filter(contract_id=contract_id, amount="800.00")
    assert [r.due_date.isoformat() for r in one_off] == ["2027-01-10"]

    listing = admin_client.get("/api/v1/crm/receivables")
    assert listing.status_code == 200

    again = admin_client.post(f"/api/v1/contracts/{contract_id}/confirm", {}, format="json")
    assert again.status_code == 200
    assert again.data["data"]["receivables_created"] == 0
    assert Receivable.objects.filter(contract_id=contract_id).count() == 8


def test_service_line_inherits_sla_and_deliverables_from_catalog(admin_client):
    client = ClientFactory.create(name="Cliente Catalogo", cnpj="40444555000166")
    service = admin_client.post(
        "/api/v1/services",
        {
            "name": "Social Catalogo",
            "is_active": True,
            "display_order": 61,
            "base_price": "1500.00",
            "sla_days": 10,
            "deliverables": "4 posts por mes",
        },
        format="json",
    ).data["data"]["service"]["id"]
    created = admin_client.post(
        "/api/v1/contracts",
        {
            "client": str(client.pk),
            "payment_method": "boleto",
            "status": "submitted",
            "service_lines": [
                {"service": service, "service_type": "one_off", "amount": "1500.00"},
                {
                    "service": service,
                    "service_type": "one_off",
                    "amount": "900.00",
                    "sla_days": 3,
                    "deliverables": "Pacote especial",
                },
            ],
        },
        format="json",
    )
    assert created.status_code == 201
    lines = created.data["data"]["contract"]["service_lines"]
    inherited = next(line for line in lines if line["amount"] == "1500.00")
    assert inherited["sla_days"] == 10
    assert inherited["deliverables"] == "4 posts por mes"
    custom = next(line for line in lines if line["amount"] == "900.00")
    assert custom["sla_days"] == 3
    assert custom["deliverables"] == "Pacote especial"


def test_confirm_prefers_exact_producao_name_over_accentless_duplicate(admin_client):
    Workspace.objects.create(name="Producao")
    exact = Workspace.objects.create(name=getattr(settings, "WORKSPACE_PRODUCAO_NAME", "Produção"))
    client = ClientFactory.create(name="Cliente Duplicado", cnpj="50555666000177")
    service = admin_client.post(
        "/api/v1/services",
        {"name": "Servico Duplicado", "is_active": True, "display_order": 62},
        format="json",
    ).data["data"]["service"]["id"]
    contract_id = admin_client.post(
        "/api/v1/contracts",
        {
            "client": str(client.pk),
            "payment_method": "boleto",
            "status": "submitted",
            "service_lines": [{"service": service, "service_type": "one_off", "amount": "100.00"}],
        },
        format="json",
    ).data["data"]["contract"]["id"]
    confirm = admin_client.post(f"/api/v1/contracts/{contract_id}/confirm", {}, format="json")
    assert confirm.status_code == 200
    assert confirm.data["data"]["workspace_id"] == str(exact.pk)
