from __future__ import annotations

from datetime import date
from datetime import timedelta
from decimal import Decimal

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from blackbeans_api.clients.tests.factories import ClientFactory
from blackbeans_api.crm.models import Receivable
from blackbeans_api.governance.models import ClientContract
from blackbeans_api.governance.models import ServiceCatalog
from blackbeans_api.users.models import UserAdminAreaAccess
from blackbeans_api.users.tests.factories import UserFactory

pytestmark = pytest.mark.django_db

PASSWORD = "Str0ng!PassWord#1"


@pytest.fixture
def admin_api():
    admin = UserFactory.create(password=PASSWORD, is_staff=True, is_superuser=True, is_active=True)
    api = APIClient()
    api.force_authenticate(user=admin)
    return api


def _collab_api(*areas: str) -> APIClient:
    user = UserFactory.create(password=PASSWORD, is_staff=False, is_superuser=False, is_active=True)
    for area in areas:
        UserAdminAreaAccess.objects.create(user=user, area_key=area)
    api = APIClient()
    api.force_authenticate(user=user)
    return api


@pytest.fixture
def services():
    return (
        ServiceCatalog.objects.create(name="CRM Social Media QA", base_price=Decimal("1800"), category="Marketing"),
        ServiceCatalog.objects.create(name="CRM Site QA", base_price=Decimal("9000"), sla_days=45),
    )


def _create_contract(api, client, services, *, amount_a="1000.00", amount_b="4000.00", stage="prospecting"):
    resp = api.post(
        "/api/v1/contracts",
        {
            "client": str(client.pk),
            "payment_method": "pix",
            "pipeline_stage": stage,
            "has_cbs": True,
            "service_lines": [
                {
                    "service": str(services[0].pk),
                    "service_type": "recurring",
                    "recurrence": "monthly",
                    "amount": amount_a,
                    "starts_on": "2026-06-01",
                    "ends_on": "2026-12-01",
                    "first_due_date": "2026-06-10",
                },
                {"service": str(services[1].pk), "service_type": "one_off", "amount": amount_b, "sla_days": 45},
            ],
        },
        format="json",
    )
    assert resp.status_code == 201, resp.data
    return resp.data["data"]["contract"]


def test_contract_gets_project_and_service_codes_and_keeps_them_on_edit(admin_api, services):
    client = ClientFactory.create(name="Cliente CRM", cnpj="11222333000181")
    contract = _create_contract(admin_api, client, services)
    assert contract["project_code"].startswith("BB-")
    sids = [line["sid_code"] for line in contract["service_lines"]]
    assert all(sid and sid.startswith("SId-") for sid in sids)
    assert len(set(sids)) == 2
    # recorrente mensal 10/06 a 01/12 = 6 parcelas de 1000 + pontual 4000
    assert contract["service_lines"][0]["installments"] == 6
    assert contract["service_lines"][0]["total_amount"] == "6000.00"
    assert contract["total_amount"] == "10000.00"

    first = contract["service_lines"][0]
    resp = admin_api.patch(
        f"/api/v1/contracts/{contract['id']}",
        {
            "service_lines": [
                {
                    "id": first["id"],
                    "service": first["service_id"],
                    "service_type": "recurring",
                    "recurrence": "monthly",
                    "amount": "1500.00",
                    "starts_on": "2026-06-01",
                },
                {"service": str(services[1].pk), "service_type": "one_off", "amount": "700.00"},
            ],
        },
        format="json",
    )
    assert resp.status_code == 200, resp.data
    lines = resp.data["data"]["contract"]["service_lines"]
    assert lines[0]["id"] == first["id"]
    assert lines[0]["sid_code"] == first["sid_code"]
    assert lines[0]["amount"] == "1500.00"
    assert lines[1]["sid_code"] not in sids
    assert len(lines) == 2


def test_signature_flow_locks_contract_and_generates_receivables(admin_api, services):
    client = ClientFactory.create(name="Cliente Assina", cnpj="11222333000262")
    contract = _create_contract(admin_api, client, services, stage="review")
    url = f"/api/v1/crm/contracts/{contract['id']}"

    blocked = admin_api.patch(f"/api/v1/contracts/{contract['id']}", {"pipeline_stage": "signed"}, format="json")
    assert blocked.status_code == 400

    doc = admin_api.get(f"{url}/document")
    assert doc.status_code == 200
    assert contract["project_code"] in doc.data["data"]["text"]
    assert "CRM Social Media QA" in doc.data["data"]["text"]
    assert len(doc.data["data"]["content_hash"]) == 64

    contractor = admin_api.post(
        f"{url}/signatures",
        {"party": "contractor", "signer_name": "Bruno", "signer_doc": "bruno@blackbeans.com.br"},
        format="json",
    )
    assert contractor.status_code == 201
    assert contractor.data["data"]["contractor_signed"] is True
    assert contractor.data["data"]["client_signed"] is False
    assert contractor.data["data"]["contract"]["signed_at"] is None

    missing_doc = admin_api.post(f"{url}/signatures", {"party": "client", "signer_name": "Ana"}, format="json")
    assert missing_doc.status_code == 400

    signed = admin_api.post(
        f"{url}/signatures",
        {"party": "client", "signer_name": "Ana Cliente", "signer_doc": "123.456.789-00"},
        format="json",
        HTTP_USER_AGENT="pytest-agent",
        REMOTE_ADDR="10.0.0.9",
    )
    assert signed.status_code == 201, signed.data
    data = signed.data["data"]
    assert data["client_signed"] is True
    assert data["contract"]["pipeline_stage"] == "signed"
    assert data["contract"]["signed_at"]
    assert len(data["contract"]["seal_hash"]) == 64
    assert data["contract"]["contract_body"]
    assert data["signatures"][-1]["ip_address"] == "10.0.0.9"
    assert data["signatures"][-1]["user_agent"] == "pytest-agent"
    # mensal a partir de 10/06 ate o fim da vigencia (01/12): jun..nov = 6 parcelas + 1 avulso
    assert data["receivables_created"] == 7
    assert Receivable.objects.filter(contract_id=contract["id"]).count() == 7
    first_due = Receivable.objects.filter(contract_id=contract["id"]).order_by("due_date").first()
    assert first_due.due_date == date(2026, 6, 10)

    again = admin_api.post(
        f"{url}/signatures",
        {"party": "client", "signer_name": "Ana", "signer_doc": "1"},
        format="json",
    )
    assert again.status_code == 409

    locked = admin_api.patch(
        f"/api/v1/contracts/{contract['id']}",
        {"service_lines": [{"service": str(services[0].pk), "service_type": "one_off", "amount": "1.00"}]},
        format="json",
    )
    assert locked.status_code == 400
    notes = admin_api.patch(f"/api/v1/contracts/{contract['id']}", {"notes": "ok"}, format="json")
    assert notes.status_code == 200

    assert admin_api.delete(f"/api/v1/contracts/{contract['id']}").status_code == 409

    regen = admin_api.post(f"{url}/receivables/generate")
    assert regen.status_code == 201
    assert regen.data["data"]["created"] == []


def test_external_signed_copy_requires_pdf(admin_api, services, settings, tmp_path):
    settings.MEDIA_ROOT = str(tmp_path)
    client = ClientFactory.create(name="Cliente Externo", cnpj="11222333000343")
    contract = _create_contract(admin_api, client, services)
    url = f"/api/v1/crm/contracts/{contract['id']}/signatures"

    no_file = admin_api.post(url, {"party": "external"}, format="multipart")
    assert no_file.status_code == 400
    wrong = admin_api.post(
        url,
        {"party": "external", "file": SimpleUploadedFile("via.txt", b"x", content_type="text/plain")},
        format="multipart",
    )
    assert wrong.status_code == 400
    ok = admin_api.post(
        url,
        {"party": "external", "file": SimpleUploadedFile("via.pdf", b"%PDF-1.4", content_type="application/pdf")},
        format="multipart",
    )
    assert ok.status_code == 201, ok.data
    assert ok.data["data"]["contract"]["pipeline_stage"] == "signed"
    assert ok.data["data"]["signatures"][0]["file_name"] == "via.pdf"


def test_receivable_payment_and_overdue_filter(admin_api, services):
    client = ClientFactory.create(name="Cliente Cobranca", cnpj="11222333000424")
    contract = _create_contract(admin_api, client, services)
    yesterday = (date.today() - timedelta(days=1)).isoformat()
    created = admin_api.post(
        "/api/v1/crm/receivables",
        {"contract": contract["id"], "due_date": yesterday, "amount": "250.00"},
        format="json",
    )
    assert created.status_code == 201, created.data
    rec_id = created.data["data"]["receivable"]["id"]
    assert created.data["data"]["receivable"]["client_name"] == "Cliente Cobranca"

    overdue = admin_api.get("/api/v1/crm/receivables", {"overdue": "true"})
    assert [row["id"] for row in overdue.data["data"]["receivables"]] == [rec_id]

    paid = admin_api.patch(f"/api/v1/crm/receivables/{rec_id}", {"status": "paid"}, format="json")
    assert paid.status_code == 200
    assert paid.data["data"]["receivable"]["paid_at"] == date.today().isoformat()
    assert admin_api.get("/api/v1/crm/receivables", {"overdue": "true"}).data["data"]["receivables"] == []

    back = admin_api.patch(f"/api/v1/crm/receivables/{rec_id}", {"status": "pending"}, format="json")
    assert back.data["data"]["receivable"]["paid_at"] is None

    other = _create_contract(admin_api, ClientFactory.create(cnpj="11222333000505"), services)
    wrong_line = admin_api.post(
        "/api/v1/crm/receivables",
        {
            "contract": contract["id"],
            "line": other["service_lines"][0]["id"],
            "due_date": yesterday,
            "amount": "10.00",
        },
        format="json",
    )
    assert wrong_line.status_code == 400


def test_dashboard_separates_contracted_from_pipeline(admin_api, services):
    signed_client = ClientFactory.create(name="Assinado SA", cnpj="11222333000686")
    open_client = ClientFactory.create(name="Prospect SA", cnpj="11222333000767")
    signed = _create_contract(admin_api, signed_client, services, amount_a="1000.00", amount_b="9000.00")
    _create_contract(admin_api, open_client, services, amount_a="500.00", amount_b="1500.00", stage="proposal")
    cancelled = _create_contract(admin_api, open_client, services)
    ClientContract.objects.filter(pk=cancelled["id"]).update(status=ClientContract.Status.CANCELLED)

    admin_api.post(
        f"/api/v1/crm/contracts/{signed['id']}/signatures",
        {"party": "client", "signer_name": "Fulano", "signer_doc": "1"},
        format="json",
    )
    admin_api.post(
        "/api/v1/crm/expenses",
        {"date": "2026-11-20", "description": "Freela", "amount": "1000.00", "contract": signed["id"]},
        format="json",
    )
    admin_api.post(
        "/api/v1/crm/expenses",
        {"date": "2026-11-25", "description": "Licencas", "amount": "500.00", "category": "fixed_expense"},
        format="json",
    )
    goal = admin_api.post("/api/v1/crm/goals", {"title": "Meta", "target": "20000.00"}, format="json")
    assert goal.status_code == 201

    resp = admin_api.get("/api/v1/crm/dashboard")
    assert resp.status_code == 200
    data = resp.data["data"]
    # contratado = 6 x 1000 (recorrente) + 9000; funil = 6 x 500 + 1500
    assert data["summary"]["contracted_gross"] == "15000.00"
    assert data["summary"]["contracted_taxes"] == "1725.00"
    assert data["summary"]["contracted_net"] == "13275.00"
    assert data["summary"]["pipeline_gross"] == "4500.00"
    assert data["summary"]["pipeline_count"] == 1
    assert data["summary"]["projection_total"] == "19500.00"
    assert data["dre"]["expenses"] == "1500.00"
    assert data["dre"]["result"] == "11775.00"
    assert data["goals"][0]["percent"] == 75.0
    stages = {row["stage"]: row for row in data["pipeline_stages"]}
    assert stages["proposal"]["amount"] == "4500.00"
    top_client = data["by_client"][0]
    assert top_client["client_name"] == "Assinado SA"
    assert {s["service_name"]: s["amount"] for s in top_client["services"]} == {
        "CRM Site QA": "9000.00",
        "CRM Social Media QA": "6000.00",
    }
    row = data["dre_by_contract"][0]
    assert row["revenue"] == "15000.00"
    assert row["costs"] == "1000.00"
    assert row["net"] == "12275.00"
    # contratado == soma das cobrancas geradas na assinatura
    assert data["receivables"]["pending"] == "15000.00"

    settings_resp = admin_api.patch("/api/v1/crm/settings", {"tax_rate": "0.06"}, format="json")
    assert settings_resp.status_code == 200
    assert admin_api.get("/api/v1/crm/dashboard").data["data"]["summary"]["contracted_taxes"] == "900.00"
    assert admin_api.patch("/api/v1/crm/settings", {"tax_rate": "6"}, format="json").status_code == 400


def test_templates_default_is_unique_and_used_in_document(admin_api, services):
    first = admin_api.post("/api/v1/crm/templates", {"name": "A", "body": "A {{CLIENTE_NOME}}", "is_default": True}, format="json")
    second = admin_api.post("/api/v1/crm/templates", {"name": "B", "body": "B {{PROJETO_NUM}}", "is_default": True}, format="json")
    assert first.status_code == second.status_code == 201
    listing = admin_api.get("/api/v1/crm/templates").data["data"]
    defaults = [tpl for tpl in listing["templates"] if tpl["is_default"]]
    assert [tpl["name"] for tpl in defaults] == ["B"]
    assert "{{CLIENTE_NOME}}" in listing["placeholders"]

    client = ClientFactory.create(name="Modelo SA", cnpj="11222333000848")
    contract = _create_contract(admin_api, client, services)
    doc = admin_api.get(f"/api/v1/crm/contracts/{contract['id']}/document").data["data"]
    assert doc["text"] == f"B {contract['project_code']}"
    preview = admin_api.post(
        f"/api/v1/crm/contracts/{contract['id']}/document",
        {"body": "Oi {{CLIENTE_NOME}}"},
        format="json",
    )
    assert preview.data["data"]["text"] == "Oi Modelo SA"


def test_area_permissions():
    sales_only = _collab_api("sales")
    billing = _collab_api("billing")
    nobody = _collab_api()
    client = ClientFactory.create(name="Perm SA", cnpj="11222333000929")
    service = ServiceCatalog.objects.create(name="CRM Perm QA")
    contract = ClientContract.objects.create(client=client)
    contract.service_lines.create(service=service, amount=Decimal("10"))

    assert sales_only.get("/api/v1/crm/dashboard").status_code == 403
    assert sales_only.get(f"/api/v1/crm/contracts/{contract.pk}/document").status_code == 200
    assert sales_only.get("/api/v1/crm/settings").status_code == 200
    assert sales_only.patch("/api/v1/crm/settings", {"tax_rate": "0.1"}, format="json").status_code == 403
    assert billing.get("/api/v1/crm/dashboard").status_code == 200
    assert billing.get("/api/v1/crm/receivables").status_code == 200
    assert billing.get(f"/api/v1/crm/contracts/{contract.pk}/document").status_code == 403
    assert nobody.get("/api/v1/crm/settings").status_code == 403
    assert nobody.get("/api/v1/crm/expenses").status_code == 403


def test_client_crm_fields_round_trip(admin_api):
    resp = admin_api.post(
        "/api/v1/clients",
        {
            "name": "Cliente Campos",
            "cnpj": "11.222.333/0010-00",
            "financial_emails": "fin@cliente.com",
            "email": "contato@cliente.com",
            "phone": "(11) 99999-0000",
            "representative_name": "Roberto",
            "fiscal_cbs": True,
            "fiscal_nd": True,
        },
        format="json",
    )
    assert resp.status_code == 201, resp.data
    data = resp.data["data"]["client"]
    assert data["email"] == "contato@cliente.com"
    assert data["representative_name"] == "Roberto"
    assert data["fiscal_cbs"] is True
    assert data["fiscal_nf"] is True


def test_contractor_signs_once_and_document_flags_missing_company_data(admin_api, services):
    client = ClientFactory.create(name="Cliente Contratada", cnpj="11222333000848")
    contract = _create_contract(admin_api, client, services)
    url = f"/api/v1/crm/contracts/{contract['id']}"

    doc = admin_api.get(f"{url}/document").data["data"]
    assert set(doc["company_missing"]) == {"CNPJ", "endereco", "representante legal"}

    first = admin_api.post(f"{url}/signatures", {"party": "contractor", "signer_name": "Diretor"}, format="json")
    assert first.status_code == 201
    again = admin_api.post(f"{url}/signatures", {"party": "contractor", "signer_name": "Diretor"}, format="json")
    assert again.status_code == 409
    assert again.data["error"]["code"] == "contractor_already_signed"

    admin_api.patch(
        "/api/v1/crm/settings",
        {"company_cnpj": "12345678000190", "company_address": "Rua A, 1", "company_representative": "Fulano"},
        format="json",
    )
    assert admin_api.get(f"{url}/document").data["data"]["company_missing"] == []


def test_cancelling_signed_sale_cancels_open_receivables_and_reactivating_restores(admin_api, services):
    client = ClientFactory.create(name="Cliente Cancela", cnpj="11222333000929")
    contract = _create_contract(admin_api, client, services)
    signed = admin_api.post(
        f"/api/v1/crm/contracts/{contract['id']}/signatures",
        {"party": "client", "signer_name": "Fulano", "signer_doc": "1"},
        format="json",
    )
    assert signed.data["data"]["receivables_created"] == 7
    paid = Receivable.objects.filter(contract_id=contract["id"]).order_by("due_date").first()
    admin_api.patch(f"/api/v1/crm/receivables/{paid.pk}", {"status": "paid"}, format="json")

    assert admin_api.post(f"/api/v1/contracts/{contract['id']}/cancel").status_code == 200
    statuses = list(Receivable.objects.filter(contract_id=contract["id"]).values_list("status", flat=True))
    assert statuses.count("paid") == 1
    assert statuses.count("cancelled") == 6
    dashboard = admin_api.get("/api/v1/crm/dashboard").data["data"]
    assert dashboard["receivables"]["pending"] == "0.00"
    assert dashboard["summary"]["contracted_gross"] == "0.00"

    assert admin_api.post(f"/api/v1/contracts/{contract['id']}/reactivate").status_code == 200
    statuses = list(Receivable.objects.filter(contract_id=contract["id"]).values_list("status", flat=True))
    assert statuses.count("pending") == 6
    assert statuses.count("paid") == 1
