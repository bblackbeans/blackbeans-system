"""CRM e Faturamento (integra o modulo "Little B" do administrativo).

Vendas, clientes e catalogo continuam em ``clients``/``governance``; aqui ficam
as pecas novas: sequencias de codigo (BB/SId), modelos de minuta, trilha de
assinatura, cobrancas, despesas, metas e configuracoes de faturamento.
"""

from __future__ import annotations

import uuid
from decimal import Decimal

from django.conf import settings
from django.db import models
from django.utils.translation import gettext_lazy as _


class CodeSequence(models.Model):
    """Contador global para os codigos BB-AAAA-MM-DD-00000 e SId-00000."""

    key = models.CharField(max_length=32, unique=True)
    value = models.PositiveBigIntegerField(default=0)

    def __str__(self) -> str:
        return f"{self.key}={self.value}"


class BillingSettings(models.Model):
    """Configuracao unica (pk=1): aliquota de tributos e dados da contratada."""

    tax_rate = models.DecimalField(max_digits=6, decimal_places=4, default=Decimal("0.1150"))
    company_name = models.CharField(max_length=255, blank=True, default="Black Beans")
    company_cnpj = models.CharField(max_length=32, blank=True, default="")
    company_address = models.CharField(max_length=255, blank=True, default="")
    company_representative = models.CharField(max_length=255, blank=True, default="")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Billing settings")
        verbose_name_plural = _("Billing settings")

    def __str__(self) -> str:
        return f"Faturamento (tributos {self.tax_rate})"

    @classmethod
    def load(cls) -> BillingSettings:
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class ContractTemplate(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    body = models.TextField()
    is_default = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-is_default", "name"]

    def __str__(self) -> str:
        return self.name


def signature_upload_to(instance: ContractSignatureEvent, filename: str) -> str:
    return f"crm/signatures/{instance.contract_id}/{uuid.uuid4().hex}_{filename}"


class ContractSignatureEvent(models.Model):
    class Party(models.TextChoices):
        CONTRACTOR = "contractor", _("Contratada")
        CLIENT = "client", _("Contratante")
        EXTERNAL = "external", _("Via assinada externamente")

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    contract = models.ForeignKey(
        "governance.ClientContract",
        on_delete=models.CASCADE,
        related_name="signature_events",
    )
    party = models.CharField(max_length=16, choices=Party.choices)
    signer_name = models.CharField(max_length=255)
    signer_doc = models.CharField(max_length=255, blank=True, default="")
    ip_address = models.CharField(max_length=64, blank=True, default="")
    user_agent = models.CharField(max_length=512, blank=True, default="")
    content_hash = models.CharField(max_length=64, blank=True, default="")
    file = models.FileField(upload_to=signature_upload_to, blank=True, null=True, max_length=512)
    notes = models.TextField(blank=True, default="")
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
    )
    signed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["signed_at"]

    def __str__(self) -> str:
        return f"{self.get_party_display()} - {self.signer_name}"


class Receivable(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", _("Pendente")
        PAID = "paid", _("Pago")
        CANCELLED = "cancelled", _("Cancelado")

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    contract = models.ForeignKey(
        "governance.ClientContract",
        on_delete=models.CASCADE,
        related_name="receivables",
    )
    line = models.ForeignKey(
        "governance.ContractServiceLine",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="receivables",
    )
    due_date = models.DateField()
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    paid_at = models.DateField(null=True, blank=True)
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["due_date", "created_at"]
        indexes = [models.Index(fields=["status", "due_date"])]

    def __str__(self) -> str:
        return f"{self.due_date} - {self.amount}"


class Expense(models.Model):
    class Category(models.TextChoices):
        VARIABLE_COST = "variable_cost", _("Custo variavel")
        FIXED_EXPENSE = "fixed_expense", _("Despesa fixa")

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    date = models.DateField()
    description = models.CharField(max_length=255)
    category = models.CharField(max_length=24, choices=Category.choices, default=Category.VARIABLE_COST)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    contract = models.ForeignKey(
        "governance.ClientContract",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="expenses",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-date", "-created_at"]

    def __str__(self) -> str:
        return self.description


class RevenueGoal(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    title = models.CharField(max_length=255)
    target = models.DecimalField(max_digits=14, decimal_places=2)
    period_label = models.CharField(max_length=60, blank=True, default="")
    starts_on = models.DateField(null=True, blank=True)
    ends_on = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.title
