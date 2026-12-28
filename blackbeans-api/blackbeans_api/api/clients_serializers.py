from __future__ import annotations

import re

from rest_framework import serializers

from blackbeans_api.clients.models import Client


def _normalize_cnpj(value: str) -> str:
    return re.sub(r"\D", "", value or "")


def _normalize_financial_emails(value: str) -> str:
    parts = [item.strip().lower() for item in (value or "").replace(",", ";").split(";")]
    return ";".join([item for item in parts if item])


def _validate_portfolio_id(value):
    if value is None:
        return None
    from blackbeans_api.governance.models import Portfolio

    if not Portfolio.objects.filter(pk=value).exists():
        raise serializers.ValidationError("Portfolio do portal nao encontrado.")
    return value


def _portal_portfolio_name(client: Client) -> str | None:
    if not client.portal_portfolio_id:
        return None
    cached = client.__dict__.get("portal_portfolio")
    if cached is not None and str(cached.pk) == str(client.portal_portfolio_id):
        return cached.name or None
    from blackbeans_api.governance.models import Portfolio

    name = Portfolio.objects.filter(pk=client.portal_portfolio_id).values_list("name", flat=True).first()
    return name or None


def _validate_financial_emails(value: str) -> str:
    normalized = _normalize_financial_emails(value)
    if not normalized:
        raise serializers.ValidationError("Informe ao menos um e-mail financeiro.")
    email_re = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
    invalid = [email for email in normalized.split(";") if not email_re.match(email)]
    if invalid:
        raise serializers.ValidationError(f"E-mail(s) invalido(s): {', '.join(invalid)}.")
    return normalized


class ClientCreateSerializer(serializers.ModelSerializer):
    portal_password = serializers.CharField(write_only=True, required=False, allow_blank=True)
    portal_username = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    portal_enabled = serializers.BooleanField(required=False)
    portal_default_project_id = serializers.UUIDField(required=False, allow_null=True)
    portal_default_board_id = serializers.UUIDField(required=False, allow_null=True)
    portal_portfolio_id = serializers.UUIDField(required=False, allow_null=True)

    class Meta:
        model = Client
        fields = (
            "name",
            "cnpj",
            "contact_name",
            "financial_emails",
            "status",
            "description",
            "email",
            "phone",
            "representative_name",
            "fiscal_nf",
            "fiscal_iss",
            "fiscal_cbs",
            "fiscal_nd",
            "portal_username",
            "portal_password",
            "portal_enabled",
            "portal_default_project_id",
            "portal_default_board_id",
            "portal_portfolio_id",
        )
        extra_kwargs = {
            "cnpj": {"required": True},
            "status": {"required": False},
            "contact_name": {"required": False, "allow_blank": True, "default": ""},
            "financial_emails": {"required": False, "allow_blank": True, "default": ""},
            "description": {"required": False, "allow_blank": True, "default": ""},
            "email": {"required": False, "allow_blank": True},
            "phone": {"required": False, "allow_blank": True},
            "representative_name": {"required": False, "allow_blank": True},
        }

    def validate_cnpj(self, value):
        if value is None:
            raise serializers.ValidationError("Informe o CNPJ.")
        normalized = _normalize_cnpj(value)
        if len(normalized) != 14:
            raise serializers.ValidationError("CNPJ deve ter 14 digitos.")
        return normalized

    def validate_financial_emails(self, value):
        return _validate_financial_emails(value)

    def validate_portal_username(self, value):
        if value is None:
            return None
        cleaned = str(value).strip()
        return cleaned or None

    def validate_portal_default_project_id(self, value):
        if value is None:
            return None
        from blackbeans_api.governance.models import Project

        if not Project.objects.filter(pk=value).exists():
            raise serializers.ValidationError("Projeto padrao do portal nao encontrado.")
        return value

    def validate_portal_default_board_id(self, value):
        if value is None:
            return None
        from blackbeans_api.governance.models import Board

        if not Board.objects.filter(pk=value).exists():
            raise serializers.ValidationError("Quadro padrao do portal nao encontrado.")
        return value

    def validate_portal_portfolio_id(self, value):
        return _validate_portfolio_id(value)

    def create(self, validated_data):
        portal_password = validated_data.pop("portal_password", "") or ""
        portal_username = validated_data.get("portal_username")
        portal_enabled = validated_data.get("portal_enabled", False)
        project_id = validated_data.pop("portal_default_project_id", None)
        board_id = validated_data.pop("portal_default_board_id", None)
        portfolio_id = validated_data.pop("portal_portfolio_id", None)
        if portal_enabled and not portal_username:
            raise serializers.ValidationError(
                {"portal_username": "Informe o usuario do portal quando o acesso estiver ativo."},
            )
        if portal_enabled and not portal_password:
            raise serializers.ValidationError(
                {"portal_password": "Informe a senha do portal quando o acesso estiver ativo."},
            )
        client = Client(**validated_data)
        client.portal_default_project_id = project_id
        client.portal_default_board_id = board_id
        client.portal_portfolio_id = portfolio_id
        if portal_password:
            client.set_portal_password(portal_password)
        client.save()
        return client


class ClientUpdateSerializer(serializers.ModelSerializer):
    portal_password = serializers.CharField(write_only=True, required=False, allow_blank=True)
    portal_username = serializers.CharField(required=False, allow_blank=True, allow_null=True)
    portal_enabled = serializers.BooleanField(required=False)
    portal_default_project_id = serializers.UUIDField(required=False, allow_null=True)
    portal_default_board_id = serializers.UUIDField(required=False, allow_null=True)
    portal_portfolio_id = serializers.UUIDField(required=False, allow_null=True)

    class Meta:
        model = Client
        fields = (
            "name",
            "cnpj",
            "contact_name",
            "financial_emails",
            "status",
            "description",
            "email",
            "phone",
            "representative_name",
            "fiscal_nf",
            "fiscal_iss",
            "fiscal_cbs",
            "fiscal_nd",
            "portal_username",
            "portal_password",
            "portal_enabled",
            "portal_default_project_id",
            "portal_default_board_id",
            "portal_portfolio_id",
        )
        extra_kwargs = {
            "name": {"required": False},
            "cnpj": {"required": False},
            "contact_name": {"required": False, "allow_blank": True},
            "financial_emails": {"required": False, "allow_blank": True},
            "status": {"required": False},
            "description": {"required": False, "allow_blank": True},
            "email": {"required": False, "allow_blank": True},
            "phone": {"required": False, "allow_blank": True},
            "representative_name": {"required": False, "allow_blank": True},
        }

    def validate_cnpj(self, value):
        if value is None:
            return None
        normalized = _normalize_cnpj(value)
        if len(normalized) != 14:
            raise serializers.ValidationError("CNPJ deve ter 14 digitos.")
        return normalized

    def validate_financial_emails(self, value):
        return _validate_financial_emails(value)

    def validate_portal_username(self, value):
        if value is None:
            return None
        cleaned = str(value).strip()
        return cleaned or None

    def validate_portal_default_project_id(self, value):
        if value is None:
            return None
        from blackbeans_api.governance.models import Project

        if not Project.objects.filter(pk=value).exists():
            raise serializers.ValidationError("Projeto padrao do portal nao encontrado.")
        return value

    def validate_portal_default_board_id(self, value):
        if value is None:
            return None
        from blackbeans_api.governance.models import Board

        if not Board.objects.filter(pk=value).exists():
            raise serializers.ValidationError("Quadro padrao do portal nao encontrado.")
        return value

    def validate_portal_portfolio_id(self, value):
        return _validate_portfolio_id(value)

    def update(self, instance, validated_data):
        portal_password = validated_data.pop("portal_password", None)
        if "portal_default_project_id" in validated_data:
            instance.portal_default_project_id = validated_data.pop("portal_default_project_id")
        if "portal_default_board_id" in validated_data:
            instance.portal_default_board_id = validated_data.pop("portal_default_board_id")
        if "portal_portfolio_id" in validated_data:
            instance.portal_portfolio_id = validated_data.pop("portal_portfolio_id")
            instance.__dict__.pop("portal_portfolio", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)

        portal_enabled = instance.portal_enabled
        portal_username = instance.portal_username
        if portal_enabled and not portal_username:
            raise serializers.ValidationError(
                {"portal_username": "Informe o usuario do portal quando o acesso estiver ativo."},
            )
        if portal_enabled and not instance.portal_password_hash and not portal_password:
            raise serializers.ValidationError(
                {"portal_password": "Informe a senha do portal quando o acesso estiver ativo."},
            )
        if portal_password:
            instance.set_portal_password(portal_password)
        instance.save()
        return instance


def client_to_representation(client: Client) -> dict:
    return {
        "id": str(client.pk),
        "name": client.name,
        "cnpj": client.cnpj,
        "contact_name": client.contact_name,
        "financial_emails": client.financial_emails,
        "status": client.status,
        "description": client.description,
        "email": client.email,
        "phone": client.phone,
        "representative_name": client.representative_name,
        "fiscal_nf": client.fiscal_nf,
        "fiscal_iss": client.fiscal_iss,
        "fiscal_cbs": client.fiscal_cbs,
        "fiscal_nd": client.fiscal_nd,
        "portal_username": client.portal_username,
        "portal_enabled": bool(client.portal_enabled),
        "portal_has_password": bool(client.portal_password_hash),
        "portal_default_project_id": (
            str(client.portal_default_project_id) if client.portal_default_project_id else None
        ),
        "portal_default_board_id": (
            str(client.portal_default_board_id) if client.portal_default_board_id else None
        ),
        "portal_portfolio_id": (
            str(client.portal_portfolio_id) if client.portal_portfolio_id else None
        ),
        "portal_portfolio_name": _portal_portfolio_name(client),
        "created_at": client.created_at.isoformat().replace("+00:00", "Z"),
        "updated_at": client.updated_at.isoformat().replace("+00:00", "Z"),
    }
