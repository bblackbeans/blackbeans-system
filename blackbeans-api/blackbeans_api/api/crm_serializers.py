from __future__ import annotations

from rest_framework import serializers

from blackbeans_api.crm.models import BillingSettings
from blackbeans_api.crm.models import ContractSignatureEvent
from blackbeans_api.crm.models import ContractTemplate
from blackbeans_api.crm.models import Expense
from blackbeans_api.crm.models import Receivable
from blackbeans_api.crm.models import RevenueGoal


class BillingSettingsSerializer(serializers.ModelSerializer):
    class Meta:
        model = BillingSettings
        fields = (
            "tax_rate",
            "company_name",
            "company_cnpj",
            "company_address",
            "company_representative",
            "updated_at",
        )
        read_only_fields = ("updated_at",)

    def validate_tax_rate(self, value):
        if value < 0 or value >= 1:
            raise serializers.ValidationError("Informe a aliquota como fracao entre 0 e 1 (ex.: 0.115 = 11,5%).")
        return value


class ContractTemplateSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContractTemplate
        fields = ("id", "name", "body", "is_default", "is_active", "created_at", "updated_at")
        read_only_fields = ("id", "created_at", "updated_at")

    def save(self, **kwargs):
        instance = super().save(**kwargs)
        if instance.is_default:
            ContractTemplate.objects.exclude(pk=instance.pk).filter(is_default=True).update(is_default=False)
        return instance


class SignatureEventSerializer(serializers.ModelSerializer):
    file_url = serializers.SerializerMethodField()
    file_name = serializers.SerializerMethodField()

    class Meta:
        model = ContractSignatureEvent
        fields = (
            "id",
            "party",
            "signer_name",
            "signer_doc",
            "ip_address",
            "user_agent",
            "content_hash",
            "notes",
            "file_url",
            "file_name",
            "signed_at",
        )
        read_only_fields = fields

    def get_file_url(self, obj) -> str | None:
        if not obj.file:
            return None
        try:
            return obj.file.url
        except ValueError:
            return None

    def get_file_name(self, obj) -> str | None:
        if not obj.file:
            return None
        return obj.file.name.rsplit("/", 1)[-1].split("_", 1)[-1]


class SignatureCreateSerializer(serializers.Serializer):
    party = serializers.ChoiceField(choices=ContractSignatureEvent.Party.choices)
    signer_name = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    signer_doc = serializers.CharField(max_length=255, required=False, allow_blank=True, default="")
    notes = serializers.CharField(required=False, allow_blank=True, default="")
    file = serializers.FileField(required=False, allow_null=True)

    ALLOWED_EXTENSIONS = (".pdf", ".p7s")

    def validate(self, attrs):
        party = attrs["party"]
        upload = attrs.get("file")
        if party == ContractSignatureEvent.Party.EXTERNAL:
            if not upload:
                raise serializers.ValidationError({"file": "Anexe a via assinada (.pdf ou .p7s)."})
            if not upload.name.lower().endswith(self.ALLOWED_EXTENSIONS):
                raise serializers.ValidationError({"file": "Envie um arquivo .pdf ou .p7s."})
        elif not attrs.get("signer_name", "").strip():
            raise serializers.ValidationError({"signer_name": "Informe o nome do signatario."})
        if party == ContractSignatureEvent.Party.CLIENT and not attrs.get("signer_doc", "").strip():
            raise serializers.ValidationError({"signer_doc": "Informe o CPF/CNPJ do signatario."})
        return attrs


class ReceivableSerializer(serializers.ModelSerializer):
    client_id = serializers.SerializerMethodField()
    client_name = serializers.SerializerMethodField()
    project_code = serializers.SerializerMethodField()
    sid_code = serializers.SerializerMethodField()
    service_name = serializers.SerializerMethodField()

    class Meta:
        model = Receivable
        fields = (
            "id",
            "contract",
            "line",
            "due_date",
            "amount",
            "status",
            "paid_at",
            "notes",
            "client_id",
            "client_name",
            "project_code",
            "sid_code",
            "service_name",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_at", "updated_at")

    def get_client_id(self, obj) -> str:
        return str(obj.contract.client_id)

    def get_client_name(self, obj) -> str:
        return obj.contract.client.name

    def get_project_code(self, obj) -> str | None:
        return obj.contract.project_code

    def get_sid_code(self, obj) -> str | None:
        return obj.line.sid_code if obj.line_id else None

    def get_service_name(self, obj) -> str | None:
        if not obj.line_id:
            return None
        return obj.line.custom_title or obj.line.service.name

    def validate(self, attrs):
        contract = attrs.get("contract", getattr(self.instance, "contract", None))
        line = attrs.get("line", getattr(self.instance, "line", None))
        if line is not None and contract is not None and line.contract_id != contract.pk:
            raise serializers.ValidationError({"line": "O servico informado nao pertence a esta venda."})
        if attrs.get("amount") is not None and attrs["amount"] <= 0:
            raise serializers.ValidationError({"amount": "Valor deve ser maior que zero."})
        return attrs


class ExpenseSerializer(serializers.ModelSerializer):
    project_code = serializers.SerializerMethodField()
    client_name = serializers.SerializerMethodField()

    class Meta:
        model = Expense
        fields = (
            "id",
            "date",
            "description",
            "category",
            "amount",
            "contract",
            "project_code",
            "client_name",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_at", "updated_at")

    def get_project_code(self, obj) -> str | None:
        return obj.contract.project_code if obj.contract_id else None

    def get_client_name(self, obj) -> str | None:
        return obj.contract.client.name if obj.contract_id else None

    def validate_amount(self, value):
        if value <= 0:
            raise serializers.ValidationError("Valor deve ser maior que zero.")
        return value


class RevenueGoalSerializer(serializers.ModelSerializer):
    class Meta:
        model = RevenueGoal
        fields = ("id", "title", "target", "period_label", "starts_on", "ends_on", "created_at", "updated_at")
        read_only_fields = ("id", "created_at", "updated_at")

    def validate(self, attrs):
        target = attrs.get("target", getattr(self.instance, "target", None))
        if target is not None and target <= 0:
            raise serializers.ValidationError({"target": "Meta deve ser maior que zero."})
        starts_on = attrs.get("starts_on", getattr(self.instance, "starts_on", None))
        ends_on = attrs.get("ends_on", getattr(self.instance, "ends_on", None))
        if starts_on and ends_on and ends_on < starts_on:
            raise serializers.ValidationError({"ends_on": "Fim deve ser maior ou igual ao inicio."})
        return attrs
