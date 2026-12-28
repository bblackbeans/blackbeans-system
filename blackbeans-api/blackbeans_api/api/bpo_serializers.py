from __future__ import annotations

from django.db import transaction
from rest_framework import serializers

from blackbeans_api.governance.models import ClientContract
from blackbeans_api.governance.models import ContractServiceLine
from blackbeans_api.governance.models import ServiceCatalog


class ServiceCatalogSerializer(serializers.ModelSerializer):
    class Meta:
        model = ServiceCatalog
        fields = (
            "id",
            "name",
            "description",
            "is_active",
            "display_order",
            "category",
            "base_price",
            "sla_days",
            "deliverables",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_at", "updated_at")


class ContractServiceLineSerializer(serializers.ModelSerializer):
    # id opcional na escrita: linhas com id sao atualizadas (mantem SId/cobrancas/projetos).
    id = serializers.UUIDField(required=False)

    class Meta:
        model = ContractServiceLine
        fields = (
            "id",
            "sid_code",
            "custom_title",
            "deliverables",
            "sla_days",
            "first_due_date",
            "service",
            "service_type",
            "recurrence",
            "recurrence_other",
            "amount",
            "starts_on",
            "ends_on",
            "notes",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("sid_code", "created_at", "updated_at")

    def validate(self, attrs):
        service_type = attrs.get("service_type", getattr(self.instance, "service_type", ContractServiceLine.ServiceType.ONE_OFF))
        recurrence = attrs.get("recurrence", getattr(self.instance, "recurrence", ""))
        starts_on = attrs.get("starts_on", getattr(self.instance, "starts_on", None))
        ends_on = attrs.get("ends_on", getattr(self.instance, "ends_on", None))
        if service_type == ContractServiceLine.ServiceType.RECURRING:
            if not recurrence:
                raise serializers.ValidationError({"recurrence": "Informe a periodicidade para servico recorrente."})
            if starts_on is None:
                raise serializers.ValidationError({"starts_on": "Informe inicio de vigencia para servico recorrente."})
        if starts_on and ends_on and ends_on < starts_on:
            raise serializers.ValidationError({"ends_on": "Termino deve ser maior ou igual ao inicio."})
        return attrs


def _with_catalog_defaults(data: dict) -> dict:
    """Linha nova sem SLA/entregaveis herda do servico do catalogo."""
    service = data.get("service")
    if service is None:
        return data
    if data.get("sla_days") is None and service.sla_days is not None:
        data["sla_days"] = service.sla_days
    if not str(data.get("deliverables") or "").strip() and service.deliverables:
        data["deliverables"] = service.deliverables
    return data


class ClientContractSerializer(serializers.ModelSerializer):
    service_lines = ContractServiceLineSerializer(many=True, write_only=True, min_length=1)

    class Meta:
        model = ClientContract
        fields = (
            "id",
            "client",
            "emits_invoice",
            "has_iss_retention",
            "has_inss_retention",
            "payment_method",
            "payment_other",
            "status",
            "notes",
            "pipeline_stage",
            "has_cbs",
            "emits_debit_note",
            "contract_body",
            "electronic_acceptance",
            "auth_method",
            "custom_clauses",
            "signature_emails",
            "service_lines",
            "created_by",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "created_by", "created_at", "updated_at")

    def validate(self, attrs):
        if self.instance is not None and self.instance.signed_at:
            locked = {"service_lines", "client"} & set(attrs)
            if locked:
                raise serializers.ValidationError(
                    {
                        "service_lines": (
                            "Contrato ja assinado: cliente e servicos nao podem mudar. "
                            "Crie uma nova venda (novo projeto) para acrescentar servicos."
                        ),
                    },
                )
            if attrs.get("pipeline_stage") not in (None, ClientContract.PipelineStage.SIGNED):
                raise serializers.ValidationError({"pipeline_stage": "Contrato assinado permanece na etapa Assinado."})
        if attrs.get("pipeline_stage") == ClientContract.PipelineStage.SIGNED and not getattr(self.instance, "signed_at", None):
            raise serializers.ValidationError(
                {"pipeline_stage": "Para mover para Assinado, registre a assinatura do cliente ou anexe a via assinada."},
            )
        payment_method = attrs.get("payment_method", getattr(self.instance, "payment_method", ClientContract.PaymentMethod.BOLETO))
        payment_other = str(attrs.get("payment_other", getattr(self.instance, "payment_other", ""))).strip()
        if payment_method == ClientContract.PaymentMethod.OTHER and not payment_other:
            raise serializers.ValidationError({"payment_other": "Descreva a forma de pagamento quando selecionar 'Outro'."})
        return attrs

    def create(self, validated_data):
        from blackbeans_api.crm.services import ensure_codes

        lines = validated_data.pop("service_lines", [])
        with transaction.atomic():
            contract = ClientContract.objects.create(**validated_data)
            for line in lines:
                line.pop("id", None)
                ContractServiceLine.objects.create(contract=contract, **_with_catalog_defaults(line))
            ensure_codes(contract)
        return contract

    def update(self, instance, validated_data):
        from blackbeans_api.crm.services import ensure_codes

        lines = validated_data.pop("service_lines", None)
        with transaction.atomic():
            for key, value in validated_data.items():
                setattr(instance, key, value)
            instance.save()
            if lines is not None:
                existing = {str(line.pk): line for line in instance.service_lines.all()}
                kept: set[str] = set()
                for data in lines:
                    line_id = data.pop("id", None)
                    current = existing.get(str(line_id)) if line_id else None
                    if current is None:
                        ContractServiceLine.objects.create(contract=instance, **_with_catalog_defaults(data))
                        continue
                    kept.add(str(current.pk))
                    for key, value in data.items():
                        setattr(current, key, value)
                    current.save()
                for line_id, line in existing.items():
                    if line_id not in kept:
                        line.delete()
            ensure_codes(instance)
        return instance

