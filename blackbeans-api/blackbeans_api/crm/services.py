from __future__ import annotations

import calendar
import hashlib
import json
from collections import defaultdict
from datetime import date
from decimal import Decimal

from django.db import transaction
from django.db.models import Prefetch
from django.utils import timezone

from blackbeans_api.crm.models import BillingSettings
from blackbeans_api.crm.models import CodeSequence
from blackbeans_api.crm.models import ContractTemplate
from blackbeans_api.crm.models import Expense
from blackbeans_api.crm.models import Receivable
from blackbeans_api.crm.models import RevenueGoal
from blackbeans_api.governance.models import ClientContract
from blackbeans_api.governance.models import ContractServiceLine

ZERO = Decimal("0.00")
CENT = Decimal("0.01")

DEFAULT_CONTRACT_TEMPLATE = """CONTRATO DE PRESTACAO DE SERVICOS
PROJETO N: {{PROJETO_NUM}} | SERVICE IDs: {{SERVICE_IDS}} | DATA: {{DATA_ATUAL}}

1. PARTES
CONTRATADA: {{CONTRATADA_NOME}} (CNPJ {{CONTRATADA_CNPJ}}), {{CONTRATADA_ENDERECO}}, representada por {{CONTRATADA_REP}}.
CONTRATANTE: {{CLIENTE_NOME}} (CNPJ/CPF {{CLIENTE_DOC}}), e-mail {{CLIENTE_EMAIL}}, WhatsApp {{CLIENTE_WHATSAPP}}, representada por {{CLIENTE_REP}}.

2. OBJETO
Prestacao dos servicos abaixo, vinculados ao Projeto {{PROJETO_NUM}}:
{{SERVICOS_LISTA}}

Escopo e observacoes: {{ESCOPO_DESCRICAO}}
{{CLAUSULAS_ADICIONAIS}}

3. CONDICOES FINANCEIRAS E FISCAIS
Valor total: {{VALOR}} | Forma de pagamento: {{CONDICAO_PAGAMENTO}}
Parametros fiscais: NF: {{FLAG_NF}} | ISS retido: {{FLAG_ISS}} | CBS: {{FLAG_CBS}} | ND: {{FLAG_ND}}.

4. VALIDADE JURIDICA
As partes reconhecem a validade deste instrumento firmado por meio eletronico, nos termos da MP n 2.200-2/2001,
da Lei n 14.063/2020 e do Codigo Civil, com trilha de auditoria e selo SHA-256.
"""

PLACEHOLDERS_HELP = [
    "{{PROJETO_NUM}}",
    "{{SERVICE_IDS}}",
    "{{DATA_ATUAL}}",
    "{{CONTRATADA_NOME}}",
    "{{CONTRATADA_CNPJ}}",
    "{{CONTRATADA_ENDERECO}}",
    "{{CONTRATADA_REP}}",
    "{{CLIENTE_NOME}}",
    "{{CLIENTE_DOC}}",
    "{{CLIENTE_EMAIL}}",
    "{{CLIENTE_WHATSAPP}}",
    "{{CLIENTE_REP}}",
    "{{SERVICOS_LISTA}}",
    "{{ESCOPO_DESCRICAO}}",
    "{{CLAUSULAS_ADICIONAIS}}",
    "{{VALOR}}",
    "{{CONDICAO_PAGAMENTO}}",
    "{{FLAG_NF}}",
    "{{FLAG_ISS}}",
    "{{FLAG_CBS}}",
    "{{FLAG_ND}}",
]

RECURRENCE_MONTHS = {
    ContractServiceLine.Recurrence.MONTHLY: 1,
    ContractServiceLine.Recurrence.BIMONTHLY: 2,
    ContractServiceLine.Recurrence.QUARTERLY: 3,
    ContractServiceLine.Recurrence.SEMIANNUAL: 6,
}
DEFAULT_RECURRING_OCCURRENCES = 12
RECURRENCE_LABELS = {
    ContractServiceLine.Recurrence.MONTHLY: "mensal",
    ContractServiceLine.Recurrence.BIMONTHLY: "bimestral",
    ContractServiceLine.Recurrence.QUARTERLY: "trimestral",
    ContractServiceLine.Recurrence.SEMIANNUAL: "semestral",
}


# --------------------------------------------------------------------------- codigos
def _next_sequence(key: str) -> int:
    with transaction.atomic():
        seq, _ = CodeSequence.objects.select_for_update().get_or_create(key=key)
        seq.value += 1
        seq.save(update_fields=["value"])
        return seq.value


def next_project_code(on: date | None = None) -> str:
    day = on or timezone.localdate()
    return f"BB-{day:%Y-%m-%d}-{_next_sequence('project'):05d}"


def next_sid_code() -> str:
    return f"SId-{_next_sequence('sid'):05d}"


def ensure_codes(contract: ClientContract) -> None:
    """Gera BB/SId que faltarem (vendas antigas ou linhas novas)."""
    if not contract.project_code:
        contract.project_code = next_project_code(timezone.localdate(contract.created_at) if contract.created_at else None)
        contract.save(update_fields=["project_code", "updated_at"])
    for line in contract.service_lines.filter(sid_code__isnull=True).order_by("created_at"):
        line.sid_code = next_sid_code()
        line.save(update_fields=["sid_code", "updated_at"])


# --------------------------------------------------------------------------- valores
def money(value) -> str:
    return str(Decimal(value or 0).quantize(CENT))


def format_brl(value) -> str:
    amount = Decimal(value or 0).quantize(CENT)
    text = f"{amount:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {text}"


def line_installments(line: ContractServiceLine) -> int:
    """Quantas cobrancas a linha gera (1 para servico pontual)."""
    return len(due_dates_for_line(line))


def line_total(line: ContractServiceLine) -> Decimal:
    """Valor contratado da linha: valor da parcela x numero de parcelas previstas."""
    return (line.amount * line_installments(line)).quantize(CENT)


def contract_total(contract: ClientContract) -> Decimal:
    return sum((line_total(line) for line in contract.service_lines.all()), ZERO)


def is_contracted(contract: ClientContract) -> bool:
    if contract.status in {ClientContract.Status.CANCELLED}:
        return False
    return bool(contract.signed_at) or contract.status in {ClientContract.Status.ACTIVE, ClientContract.Status.CLOSED}


def is_open_pipeline(contract: ClientContract) -> bool:
    if contract.status in {ClientContract.Status.CANCELLED, ClientContract.Status.CLOSED}:
        return False
    return not is_contracted(contract)


# --------------------------------------------------------------------------- minuta
def _yes_no(flag: bool) -> str:
    return "SIM" if flag else "NAO"


PAYMENT_LABELS = {
    ClientContract.PaymentMethod.BOLETO: "Boleto",
    ClientContract.PaymentMethod.TRANSFER: "Transferencia",
    ClientContract.PaymentMethod.PIX: "Pix",
}


def default_template_body() -> str:
    tpl = ContractTemplate.objects.filter(is_default=True, is_active=True).first()
    return tpl.body if tpl else DEFAULT_CONTRACT_TEMPLATE


def compile_contract_text(contract: ClientContract, body: str | None = None) -> str:
    template = body if body is not None else (contract.contract_body or default_template_body())
    company = BillingSettings.load()
    client = contract.client
    lines = list(contract.service_lines.select_related("service").order_by("created_at"))
    services_text = "\n".join(
        f"- {line.sid_code or 'SId pendente'} - {line.custom_title or line.service.name}: {format_brl(line.amount)}"
        + (
            f" ({RECURRENCE_LABELS.get(line.recurrence, line.recurrence_other or line.recurrence)}"
            + (
                f", {line_installments(line)} parcelas = {format_brl(line_total(line))}"
                if line_installments(line) > 1
                else ""
            )
            + ")"
            if line.service_type == ContractServiceLine.ServiceType.RECURRING and line.recurrence
            else ""
        )
        + (f" | SLA {line.sla_days} dias" if line.sla_days else "")
        + (f"\n  Entregaveis: {line.deliverables}" if line.deliverables else "")
        for line in lines
    )
    payment = PAYMENT_LABELS.get(contract.payment_method, contract.payment_other or "Outro")
    mapping = {
        "{{PROJETO_NUM}}": contract.project_code or "",
        "{{SERVICE_IDS}}": ", ".join(line.sid_code or "" for line in lines),
        "{{SERVICE_ID}}": ", ".join(line.sid_code or "" for line in lines),
        # depois de assinado, a data e a da assinatura (o texto e o selo nao mudam com o tempo)
        "{{DATA_ATUAL}}": (
            timezone.localdate(contract.signed_at) if contract.signed_at else timezone.localdate()
        ).strftime("%d/%m/%Y"),
        "{{CONTRATADA_NOME}}": company.company_name,
        "{{CONTRATADA_CNPJ}}": company.company_cnpj,
        "{{CONTRATADA_ENDERECO}}": company.company_address,
        "{{CONTRATADA_REP}}": company.company_representative,
        "{{CLIENTE_NOME}}": client.name,
        "{{CLIENTE_DOC}}": client.cnpj or "",
        "{{CLIENTE_EMAIL}}": client.email or client.financial_emails or "",
        "{{CLIENTE_WHATSAPP}}": client.phone or "",
        "{{CLIENTE_REP}}": client.representative_name or client.contact_name or "",
        "{{SERVICOS_LISTA}}": services_text,
        "{{ESCOPO_DESCRICAO}}": contract.notes or "Conforme proposta comercial aprovada entre as partes.",
        "{{CLAUSULAS_ADICIONAIS}}": (
            f"\nClausulas especificas / ressalvas:\n{contract.custom_clauses}" if contract.custom_clauses else ""
        ),
        "{{VALOR}}": format_brl(contract_total(contract)),
        "{{CONDICAO_PAGAMENTO}}": payment,
        "{{FLAG_NF}}": _yes_no(contract.emits_invoice),
        "{{FLAG_ISS}}": _yes_no(contract.has_iss_retention),
        "{{FLAG_CBS}}": _yes_no(contract.has_cbs),
        "{{FLAG_ND}}": _yes_no(contract.emits_debit_note),
    }
    text = template
    for key, value in mapping.items():
        text = text.replace(key, value or "")
    return text


def sha256_hex(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def compute_seal_hash(contract: ClientContract) -> str:
    trail = [
        {
            "party": ev.party,
            "signer_name": ev.signer_name,
            "signer_doc": ev.signer_doc,
            "ip": ev.ip_address,
            "user_agent": ev.user_agent,
            "signed_at": ev.signed_at.isoformat() if ev.signed_at else "",
            "content_hash": ev.content_hash,
        }
        for ev in contract.signature_events.order_by("signed_at")
    ]
    return sha256_hex(compile_contract_text(contract) + "|" + json.dumps(trail, sort_keys=True))


# --------------------------------------------------------------------------- cobrancas
def _add_months(day: date, months: int) -> date:
    month_index = day.month - 1 + months
    year = day.year + month_index // 12
    month = month_index % 12 + 1
    return date(year, month, min(day.day, calendar.monthrange(year, month)[1]))


def due_dates_for_line(line: ContractServiceLine, today: date | None = None) -> list[date]:
    first = line.first_due_date or line.starts_on or today or timezone.localdate()
    if line.service_type != ContractServiceLine.ServiceType.RECURRING:
        return [first]
    step = RECURRENCE_MONTHS.get(line.recurrence)
    if not step:
        return [first]
    dates: list[date] = []
    current = first
    while len(dates) < 120:
        if line.ends_on and current > line.ends_on:
            break
        dates.append(current)
        if not line.ends_on and len(dates) >= DEFAULT_RECURRING_OCCURRENCES:
            break
        current = _add_months(first, step * len(dates))
    return dates or [first]


def generate_receivables(contract: ClientContract) -> list[Receivable]:
    """Cria as parcelas das linhas que ainda nao tem cobranca (idempotente por linha)."""
    created: list[Receivable] = []
    with transaction.atomic():
        for line in contract.service_lines.all().order_by("created_at"):
            if line.receivables.exists():
                continue
            for due in due_dates_for_line(line):
                created.append(
                    Receivable.objects.create(contract=contract, line=line, due_date=due, amount=line.amount),
                )
    return created


# --------------------------------------------------------------------------- painel
def _goal_progress(goal: RevenueGoal, contracts: list[ClientContract]) -> dict:
    realized = ZERO
    for contract in contracts:
        if not is_contracted(contract):
            continue
        ref = timezone.localdate(contract.signed_at) if contract.signed_at else timezone.localdate(contract.created_at)
        if goal.starts_on and ref < goal.starts_on:
            continue
        if goal.ends_on and ref > goal.ends_on:
            continue
        realized += contract_total(contract)
    pct = (realized / goal.target * 100) if goal.target else ZERO
    return {
        "id": str(goal.pk),
        "title": goal.title,
        "target": money(goal.target),
        "period_label": goal.period_label,
        "starts_on": goal.starts_on.isoformat() if goal.starts_on else None,
        "ends_on": goal.ends_on.isoformat() if goal.ends_on else None,
        "realized": money(realized),
        "percent": float(round(min(pct, Decimal(100)), 1)),
        "remaining": money(max(goal.target - realized, ZERO)),
    }


def build_dashboard(today: date | None = None) -> dict:
    today = today or timezone.localdate()
    settings_obj = BillingSettings.load()
    rate = settings_obj.tax_rate
    contracts = list(
        ClientContract.objects.select_related("client")
        .prefetch_related(Prefetch("service_lines", queryset=ContractServiceLine.objects.select_related("service")))
        .order_by("-created_at"),
    )

    contracted_gross = ZERO
    pipeline_gross = ZERO
    pipeline_count = 0
    stage_totals: dict[str, dict] = {
        stage: {"stage": stage, "count": 0, "amount": ZERO} for stage in ClientContract.PipelineStage.values
    }
    by_client: dict[str, dict] = {}
    by_service: dict[str, dict] = {}
    contract_rows: list[dict] = []

    expenses_by_contract: dict[str, Decimal] = defaultdict(lambda: ZERO)
    expenses_total = ZERO
    expenses_by_category: dict[str, Decimal] = defaultdict(lambda: ZERO)
    for expense in Expense.objects.all():
        expenses_total += expense.amount
        expenses_by_category[expense.category] += expense.amount
        if expense.contract_id:
            expenses_by_contract[str(expense.contract_id)] += expense.amount

    for contract in contracts:
        if contract.status == ClientContract.Status.CANCELLED:
            continue
        total = contract_total(contract)
        contracted = is_contracted(contract)
        open_pipeline = is_open_pipeline(contract)
        if contracted:
            contracted_gross += total
        elif open_pipeline:
            pipeline_gross += total
            pipeline_count += 1
            bucket = stage_totals[contract.pipeline_stage]
            bucket["count"] += 1
            bucket["amount"] += total
        if not (contracted or open_pipeline):
            continue

        client_key = str(contract.client_id)
        client_row = by_client.setdefault(
            client_key,
            {
                "client_id": client_key,
                "client_name": contract.client.name,
                "contracted": ZERO,
                "pipeline": ZERO,
                "services": defaultdict(lambda: ZERO),
            },
        )
        for line in contract.service_lines.all():
            value = line_total(line)
            if contracted:
                client_row["contracted"] += value
                client_row["services"][line.service.name] += value
            else:
                client_row["pipeline"] += value
            service_row = by_service.setdefault(
                str(line.service_id),
                {"service_id": str(line.service_id), "service_name": line.service.name, "contracted": ZERO, "pipeline": ZERO, "lines": 0},
            )
            service_row["lines"] += 1
            if contracted:
                service_row["contracted"] += value
            else:
                service_row["pipeline"] += value

        if contracted:
            costs = expenses_by_contract.get(str(contract.pk), ZERO)
            taxes = (total * rate).quantize(CENT)
            net = total - taxes - costs
            contract_rows.append(
                {
                    "contract_id": str(contract.pk),
                    "project_code": contract.project_code,
                    "client_name": contract.client.name,
                    "revenue": money(total),
                    "taxes": money(taxes),
                    "costs": money(costs),
                    "net": money(net),
                    "margin": float(round(net / total * 100, 1)) if total else 0.0,
                },
            )

    receivables = Receivable.objects.exclude(status=Receivable.Status.CANCELLED).exclude(
        contract__status=ClientContract.Status.CANCELLED,
    )
    pending = ZERO
    overdue = ZERO
    paid = ZERO
    overdue_count = 0
    for rec in receivables:
        if rec.status == Receivable.Status.PAID:
            paid += rec.amount
        else:
            pending += rec.amount
            if rec.due_date < today:
                overdue += rec.amount
                overdue_count += 1

    taxes_real = (contracted_gross * rate).quantize(CENT)
    net_real = contracted_gross - taxes_real
    goals = [_goal_progress(goal, contracts) for goal in RevenueGoal.objects.all()]

    return {
        "tax_rate": str(rate),
        "summary": {
            "contracted_gross": money(contracted_gross),
            "contracted_taxes": money(taxes_real),
            "contracted_net": money(net_real),
            "pipeline_gross": money(pipeline_gross),
            "pipeline_count": pipeline_count,
            "projection_total": money(contracted_gross + pipeline_gross),
        },
        "dre": {
            "revenue": money(contracted_gross),
            "taxes": money(taxes_real),
            "expenses": money(expenses_total),
            "expenses_by_category": {key: money(value) for key, value in expenses_by_category.items()},
            "result": money(net_real - expenses_total),
        },
        "receivables": {
            "pending": money(pending),
            "overdue": money(overdue),
            "overdue_count": overdue_count,
            "paid": money(paid),
        },
        "pipeline_stages": [
            {"stage": row["stage"], "count": row["count"], "amount": money(row["amount"])}
            for row in stage_totals.values()
        ],
        "goals": goals,
        "by_client": sorted(
            [
                {
                    "client_id": row["client_id"],
                    "client_name": row["client_name"],
                    "contracted": money(row["contracted"]),
                    "pipeline": money(row["pipeline"]),
                    "services": [
                        {"service_name": name, "amount": money(amount)}
                        for name, amount in sorted(row["services"].items(), key=lambda item: -item[1])
                    ],
                }
                for row in by_client.values()
            ],
            key=lambda row: -Decimal(row["contracted"]),
        ),
        "by_service": sorted(
            [
                {
                    "service_id": row["service_id"],
                    "service_name": row["service_name"],
                    "contracted": money(row["contracted"]),
                    "pipeline": money(row["pipeline"]),
                    "lines": row["lines"],
                }
                for row in by_service.values()
            ],
            key=lambda row: -Decimal(row["contracted"]),
        ),
        "dre_by_contract": contract_rows,
    }
