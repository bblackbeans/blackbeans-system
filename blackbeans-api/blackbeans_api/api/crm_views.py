"""Endpoints da area CRM e Faturamento (Administracao).

Permissoes por area (``HasStaffOrAdminArea``):
- ``sales``: minuta, modelos de minuta e assinaturas da venda;
- ``billing``: painel financeiro, cobrancas, despesas, metas e configuracao de faturamento.
"""

from __future__ import annotations

from datetime import date
from uuid import UUID

from django.db import transaction
from django.db.models import Model
from django.utils import timezone
from rest_framework import serializers
from rest_framework import status
from rest_framework.parsers import FormParser
from rest_framework.parsers import JSONParser
from rest_framework.parsers import MultiPartParser
from rest_framework.permissions import BasePermission
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.views import APIView

from blackbeans_api.api.bpo_views import _contract_to_representation
from blackbeans_api.api.crm_serializers import BillingSettingsSerializer
from blackbeans_api.api.crm_serializers import ContractTemplateSerializer
from blackbeans_api.api.crm_serializers import ExpenseSerializer
from blackbeans_api.api.crm_serializers import ReceivableSerializer
from blackbeans_api.api.crm_serializers import RevenueGoalSerializer
from blackbeans_api.api.crm_serializers import SignatureCreateSerializer
from blackbeans_api.api.crm_serializers import SignatureEventSerializer
from blackbeans_api.api.permissions import HasStaffOrAdminArea
from blackbeans_api.api.permissions import user_has_admin_area
from blackbeans_api.api.responses import error_response
from blackbeans_api.api.responses import success_response
from blackbeans_api.api.utils import get_correlation_id
from blackbeans_api.crm.models import BillingSettings
from blackbeans_api.crm.models import ContractSignatureEvent
from blackbeans_api.crm.models import ContractTemplate
from blackbeans_api.crm.models import Expense
from blackbeans_api.crm.models import Receivable
from blackbeans_api.crm.models import RevenueGoal
from blackbeans_api.crm.services import DEFAULT_CONTRACT_TEMPLATE
from blackbeans_api.crm.services import PLACEHOLDERS_HELP
from blackbeans_api.crm.services import build_dashboard
from blackbeans_api.crm.services import compile_contract_text
from blackbeans_api.crm.services import compute_seal_hash
from blackbeans_api.crm.services import ensure_codes
from blackbeans_api.crm.services import generate_receivables
from blackbeans_api.crm.services import sha256_hex
from blackbeans_api.governance.models import ClientContract


def _not_found(correlation_id: str, code: str, message: str):
    return error_response(
        correlation_id=correlation_id,
        code=code,
        message=message,
        details={},
        http_status=status.HTTP_404_NOT_FOUND,
    )


def _get_contract(contract_id: UUID) -> ClientContract | None:
    return ClientContract.objects.select_related("client").filter(pk=contract_id).first()


def _client_ip(request: Request) -> str:
    forwarded = (request.META.get("HTTP_X_FORWARDED_FOR") or "").split(",")[0].strip()
    return forwarded or request.META.get("REMOTE_ADDR", "") or ""


def _parse_date(raw: str | None) -> date | None:
    if not raw:
        return None
    try:
        return date.fromisoformat(raw)
    except ValueError as exc:
        raise serializers.ValidationError({"date": f"Data invalida: {raw}. Use AAAA-MM-DD."}) from exc


class _ReadAnyWriteArea(BasePermission):
    """Leitura para quem tem billing ou sales; escrita so billing."""

    message = "Acesso restrito a perfil administrativo ou area liberada."

    def has_permission(self, request: Request, view) -> bool:
        user = request.user
        if request.method in {"GET", "HEAD", "OPTIONS"}:
            return user_has_admin_area(user, "billing") or user_has_admin_area(user, "sales")
        return user_has_admin_area(user, "billing")


# --------------------------------------------------------------------------- configuracao
class BillingSettingsView(APIView):
    permission_classes = [IsAuthenticated, _ReadAnyWriteArea]

    def get(self, request: Request):
        correlation_id = get_correlation_id(request)
        data = BillingSettingsSerializer(BillingSettings.load()).data
        return success_response(correlation_id=correlation_id, data={"settings": data})

    def patch(self, request: Request):
        correlation_id = get_correlation_id(request)
        serializer = BillingSettingsSerializer(BillingSettings.load(), data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return success_response(correlation_id=correlation_id, data={"settings": serializer.data})


# --------------------------------------------------------------------------- CRUD generico
class _ListCreateView(APIView):
    model: type[Model]
    serializer_class: type[serializers.ModelSerializer]
    list_key: str
    item_key: str

    def get_queryset(self, request: Request):
        return self.model.objects.all()

    def get(self, request: Request):
        correlation_id = get_correlation_id(request)
        rows = self.serializer_class(self.get_queryset(request), many=True).data
        return success_response(correlation_id=correlation_id, data={self.list_key: rows})

    def post(self, request: Request):
        correlation_id = get_correlation_id(request)
        serializer = self.serializer_class(data=request.data)
        serializer.is_valid(raise_exception=True)
        extra = {"created_by": request.user} if hasattr(self.model, "created_by") else {}
        obj = serializer.save(**extra)
        return success_response(
            correlation_id=correlation_id,
            data={self.item_key: self.serializer_class(obj).data},
            http_status=status.HTTP_201_CREATED,
        )


class _DetailView(APIView):
    model: type[Model]
    serializer_class: type[serializers.ModelSerializer]
    item_key: str
    not_found_message: str = "Registro nao encontrado."

    def _load(self, pk: UUID):
        return self.model.objects.filter(pk=pk).first()

    def before_save(self, obj, validated_data: dict) -> dict:
        return {}

    def patch(self, request: Request, pk: UUID):
        correlation_id = get_correlation_id(request)
        obj = self._load(pk)
        if obj is None:
            return _not_found(correlation_id, f"{self.item_key}_not_found", self.not_found_message)
        serializer = self.serializer_class(obj, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        extra = self.before_save(obj, serializer.validated_data)
        obj = serializer.save(**extra)
        return success_response(correlation_id=correlation_id, data={self.item_key: self.serializer_class(obj).data})

    def delete(self, request: Request, pk: UUID):
        correlation_id = get_correlation_id(request)
        obj = self._load(pk)
        if obj is None:
            return _not_found(correlation_id, f"{self.item_key}_not_found", self.not_found_message)
        obj.delete()
        return success_response(correlation_id=correlation_id, data={"deleted": True})


# --------------------------------------------------------------------------- modelos de minuta
class ContractTemplateListCreateView(_ListCreateView):
    permission_classes = [IsAuthenticated, HasStaffOrAdminArea("sales")]
    model = ContractTemplate
    serializer_class = ContractTemplateSerializer
    list_key = "templates"
    item_key = "template"

    def get(self, request: Request):
        response = super().get(request)
        response.data["data"]["placeholders"] = PLACEHOLDERS_HELP
        response.data["data"]["builtin_default"] = DEFAULT_CONTRACT_TEMPLATE
        return response


class ContractTemplateDetailView(_DetailView):
    permission_classes = [IsAuthenticated, HasStaffOrAdminArea("sales")]
    model = ContractTemplate
    serializer_class = ContractTemplateSerializer
    item_key = "template"
    not_found_message = "Modelo de minuta nao encontrado."


# --------------------------------------------------------------------------- minuta e assinatura
def _missing_company_fields() -> list[str]:
    company = BillingSettings.load()
    labels = {
        "company_name": "razao social",
        "company_cnpj": "CNPJ",
        "company_address": "endereco",
        "company_representative": "representante legal",
    }
    return [label for field, label in labels.items() if not str(getattr(company, field) or "").strip()]


def _document_payload(contract: ClientContract) -> dict:
    text = compile_contract_text(contract)
    return {
        "company_missing": _missing_company_fields(),
        "contract": _contract_to_representation(contract),
        "text": text,
        "content_hash": sha256_hex(text),
        "signatures": SignatureEventSerializer(contract.signature_events.order_by("signed_at"), many=True).data,
        "contractor_signed": contract.signature_events.filter(party=ContractSignatureEvent.Party.CONTRACTOR).exists(),
        "client_signed": contract.signature_events.filter(
            party__in=[ContractSignatureEvent.Party.CLIENT, ContractSignatureEvent.Party.EXTERNAL],
        ).exists(),
    }


class ContractDocumentView(APIView):
    """GET: minuta compilada + trilha. POST: pre-visualiza um texto de minuta sem salvar."""

    permission_classes = [IsAuthenticated, HasStaffOrAdminArea("sales")]

    def get(self, request: Request, contract_id: UUID):
        correlation_id = get_correlation_id(request)
        contract = _get_contract(contract_id)
        if contract is None:
            return _not_found(correlation_id, "contract_not_found", "Contrato nao encontrado.")
        ensure_codes(contract)
        return success_response(correlation_id=correlation_id, data=_document_payload(contract))

    def post(self, request: Request, contract_id: UUID):
        correlation_id = get_correlation_id(request)
        contract = _get_contract(contract_id)
        if contract is None:
            return _not_found(correlation_id, "contract_not_found", "Contrato nao encontrado.")
        body = str(request.data.get("body") or "")
        text = compile_contract_text(contract, body=body or None)
        return success_response(correlation_id=correlation_id, data={"text": text, "content_hash": sha256_hex(text)})


class ContractSignatureView(APIView):
    permission_classes = [IsAuthenticated, HasStaffOrAdminArea("sales")]
    parser_classes = [JSONParser, MultiPartParser, FormParser]

    def post(self, request: Request, contract_id: UUID):
        correlation_id = get_correlation_id(request)
        contract = _get_contract(contract_id)
        if contract is None:
            return _not_found(correlation_id, "contract_not_found", "Contrato nao encontrado.")
        if contract.status == ClientContract.Status.CANCELLED:
            return error_response(
                correlation_id=correlation_id,
                code="contract_cancelled",
                message="Venda cancelada nao pode ser assinada.",
                details={},
                http_status=status.HTTP_409_CONFLICT,
            )
        serializer = SignatureCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        party = data["party"]
        is_client_side = party in {ContractSignatureEvent.Party.CLIENT, ContractSignatureEvent.Party.EXTERNAL}
        if is_client_side and contract.signed_at:
            return error_response(
                correlation_id=correlation_id,
                code="contract_already_signed",
                message="O contratante ja assinou esta venda.",
                details={},
                http_status=status.HTTP_409_CONFLICT,
            )
        if (
            party == ContractSignatureEvent.Party.CONTRACTOR
            and contract.signature_events.filter(party=ContractSignatureEvent.Party.CONTRACTOR).exists()
        ):
            return error_response(
                correlation_id=correlation_id,
                code="contractor_already_signed",
                message="A contratada ja assinou esta venda.",
                details={},
                http_status=status.HTTP_409_CONFLICT,
            )
        if not contract.service_lines.exists():
            return error_response(
                correlation_id=correlation_id,
                code="contract_without_services",
                message="Inclua ao menos um servico antes de assinar.",
                details={},
                http_status=status.HTTP_409_CONFLICT,
            )

        with transaction.atomic():
            ensure_codes(contract)
            text = compile_contract_text(contract)
            upload = data.get("file")
            signer_name = data.get("signer_name", "").strip()
            if party == ContractSignatureEvent.Party.EXTERNAL and not signer_name:
                signer_name = contract.client.representative_name or contract.client.contact_name or contract.client.name
            ContractSignatureEvent.objects.create(
                contract=contract,
                party=party,
                signer_name=signer_name,
                signer_doc=data.get("signer_doc", "").strip(),
                notes=data.get("notes", ""),
                ip_address=_client_ip(request),
                user_agent=(request.META.get("HTTP_USER_AGENT") or "")[:512],
                content_hash=sha256_hex(text),
                file=upload,
                created_by=request.user,
            )
            update_fields = ["seal_hash", "updated_at"]
            if is_client_side:
                contract.signed_at = timezone.now()
                contract.pipeline_stage = ClientContract.PipelineStage.SIGNED
                contract.electronic_acceptance = True
                if not contract.contract_body:
                    # congela o texto assinado mesmo que o modelo padrao mude depois
                    from blackbeans_api.crm.services import default_template_body

                    contract.contract_body = default_template_body()
                    update_fields.append("contract_body")
                update_fields += ["signed_at", "pipeline_stage", "electronic_acceptance"]
            contract.seal_hash = compute_seal_hash(contract)
            contract.save(update_fields=update_fields)
            created_receivables = generate_receivables(contract) if is_client_side else []

        payload = _document_payload(contract)
        payload["receivables_created"] = len(created_receivables)
        return success_response(correlation_id=correlation_id, data=payload, http_status=status.HTTP_201_CREATED)


# --------------------------------------------------------------------------- cobrancas
class ContractReceivablesGenerateView(APIView):
    permission_classes = [IsAuthenticated, HasStaffOrAdminArea("billing")]

    def post(self, request: Request, contract_id: UUID):
        correlation_id = get_correlation_id(request)
        contract = _get_contract(contract_id)
        if contract is None:
            return _not_found(correlation_id, "contract_not_found", "Contrato nao encontrado.")
        created = generate_receivables(contract)
        return success_response(
            correlation_id=correlation_id,
            data={"created": ReceivableSerializer(created, many=True).data},
            http_status=status.HTTP_201_CREATED,
        )


class ReceivableListCreateView(_ListCreateView):
    permission_classes = [IsAuthenticated, HasStaffOrAdminArea("billing")]
    model = Receivable
    serializer_class = ReceivableSerializer
    list_key = "receivables"
    item_key = "receivable"

    def get_queryset(self, request: Request):
        qs = Receivable.objects.select_related("contract__client", "line__service")
        params = request.query_params
        if params.get("status"):
            qs = qs.filter(status=params["status"])
        if params.get("client_id"):
            qs = qs.filter(contract__client_id=params["client_id"])
        if params.get("contract_id"):
            qs = qs.filter(contract_id=params["contract_id"])
        if params.get("overdue") == "true":
            qs = qs.filter(status=Receivable.Status.PENDING, due_date__lt=timezone.localdate())
        due_from = _parse_date(params.get("due_from"))
        due_to = _parse_date(params.get("due_to"))
        if due_from:
            qs = qs.filter(due_date__gte=due_from)
        if due_to:
            qs = qs.filter(due_date__lte=due_to)
        return qs[:1000]


class ReceivableDetailView(_DetailView):
    permission_classes = [IsAuthenticated, HasStaffOrAdminArea("billing")]
    model = Receivable
    serializer_class = ReceivableSerializer
    item_key = "receivable"
    not_found_message = "Cobranca nao encontrada."

    def before_save(self, obj, validated_data: dict) -> dict:
        new_status = validated_data.get("status")
        if new_status == Receivable.Status.PAID and not validated_data.get("paid_at") and not obj.paid_at:
            return {"paid_at": timezone.localdate()}
        if new_status in {Receivable.Status.PENDING, Receivable.Status.CANCELLED}:
            return {"paid_at": None}
        return {}


# --------------------------------------------------------------------------- despesas e metas
class ExpenseListCreateView(_ListCreateView):
    permission_classes = [IsAuthenticated, HasStaffOrAdminArea("billing")]
    model = Expense
    serializer_class = ExpenseSerializer
    list_key = "expenses"
    item_key = "expense"

    def get_queryset(self, request: Request):
        qs = Expense.objects.select_related("contract__client")
        if request.query_params.get("contract_id"):
            qs = qs.filter(contract_id=request.query_params["contract_id"])
        return qs[:1000]


class ExpenseDetailView(_DetailView):
    permission_classes = [IsAuthenticated, HasStaffOrAdminArea("billing")]
    model = Expense
    serializer_class = ExpenseSerializer
    item_key = "expense"
    not_found_message = "Despesa nao encontrada."


class RevenueGoalListCreateView(_ListCreateView):
    permission_classes = [IsAuthenticated, HasStaffOrAdminArea("billing")]
    model = RevenueGoal
    serializer_class = RevenueGoalSerializer
    list_key = "goals"
    item_key = "goal"


class RevenueGoalDetailView(_DetailView):
    permission_classes = [IsAuthenticated, HasStaffOrAdminArea("billing")]
    model = RevenueGoal
    serializer_class = RevenueGoalSerializer
    item_key = "goal"
    not_found_message = "Meta nao encontrada."


# --------------------------------------------------------------------------- painel
class CrmDashboardView(APIView):
    permission_classes = [IsAuthenticated, HasStaffOrAdminArea("billing")]

    def get(self, request: Request):
        correlation_id = get_correlation_id(request)
        return success_response(correlation_id=correlation_id, data=build_dashboard())
