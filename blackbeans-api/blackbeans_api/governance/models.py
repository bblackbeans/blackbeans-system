import uuid

from django.conf import settings
from django.db import models
from django.db.models import CASCADE
from django.db.models import CharField
from django.db.models import DateTimeField
from django.db.models import DateField
from django.db.models import DecimalField
from django.db.models import ForeignKey
from django.db.models import JSONField
from django.db.models import TextField
from django.db.models import UniqueConstraint
from django.db.models import UUIDField
from django.utils.translation import gettext_lazy as _


class Workspace(models.Model):
    """Stub de workspace para RBAC ate o Epic 2 enriquecer o dominio operacional."""

    id = UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = CharField(_("Name"), max_length=255)
    client = ForeignKey(
        "clients.Client",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="workspaces",
    )
    created_at = DateTimeField(auto_now_add=True)
    updated_at = DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Workspace")
        verbose_name_plural = _("Workspaces")

    def __str__(self) -> str:
        return self.name


class Portfolio(models.Model):
    id = UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workspace = ForeignKey(Workspace, on_delete=CASCADE, related_name="portfolios")
    name = CharField(_("Name"), max_length=255, blank=True, default="")
    description = TextField(blank=True, default="")
    created_at = DateTimeField(auto_now_add=True)
    updated_at = DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Portfolio")
        verbose_name_plural = _("Portfolios")

    def __str__(self) -> str:
        return self.name or str(self.pk)


class ServiceCatalog(models.Model):
    id = UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = CharField(max_length=255, unique=True)
    description = TextField(blank=True, default="")
    is_active = models.BooleanField(default=True)
    display_order = models.PositiveIntegerField(default=100)
    category = CharField(max_length=120, blank=True, default="")
    base_price = DecimalField(max_digits=12, decimal_places=2, default=0)
    sla_days = models.PositiveIntegerField(null=True, blank=True)
    deliverables = TextField(blank=True, default="")
    created_at = DateTimeField(auto_now_add=True)
    updated_at = DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Service Catalog")
        verbose_name_plural = _("Service Catalog")
        indexes = [models.Index(fields=["is_active", "display_order"])]

    def __str__(self) -> str:
        return self.name


class ClientContract(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", _("Draft")
        SUBMITTED = "submitted", _("Submitted")
        ACTIVE = "active", _("Active")
        CLOSED = "closed", _("Closed")
        CANCELLED = "cancelled", _("Cancelled")

    class PipelineStage(models.TextChoices):
        PROSPECTING = "prospecting", _("Prospecting")
        PROPOSAL = "proposal", _("Proposal sent")
        REVIEW = "review", _("Pre-signature review")
        SIGNED = "signed", _("Signed")

    class PaymentMethod(models.TextChoices):
        BOLETO = "boleto", _("Boleto")
        TRANSFER = "transfer", _("Transfer")
        PIX = "pix", _("Pix")
        OTHER = "other", _("Other")

    id = UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    client = ForeignKey("clients.Client", on_delete=CASCADE, related_name="contracts")
    emits_invoice = models.BooleanField(default=True)
    has_iss_retention = models.BooleanField(default=False)
    has_inss_retention = models.BooleanField(default=False)
    payment_method = CharField(max_length=24, choices=PaymentMethod.choices, default=PaymentMethod.BOLETO)
    payment_other = CharField(max_length=255, blank=True, default="")
    status = CharField(max_length=24, choices=Status.choices, default=Status.DRAFT)
    notes = TextField(blank=True, default="")
    # CRM/Faturamento (vindo do Little B)
    project_code = CharField(max_length=32, unique=True, null=True, blank=True)
    pipeline_stage = CharField(max_length=16, choices=PipelineStage.choices, default=PipelineStage.PROSPECTING)
    has_cbs = models.BooleanField(default=False)
    emits_debit_note = models.BooleanField(default=False)
    contract_body = TextField(blank=True, default="")
    electronic_acceptance = models.BooleanField(default=False)
    auth_method = CharField(max_length=120, blank=True, default="")
    custom_clauses = TextField(blank=True, default="")
    signature_emails = TextField(blank=True, default="")
    signed_at = DateTimeField(null=True, blank=True)
    seal_hash = CharField(max_length=64, blank=True, default="")
    created_by = ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="created_contracts",
    )
    created_at = DateTimeField(auto_now_add=True)
    updated_at = DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Client Contract")
        verbose_name_plural = _("Client Contracts")
        indexes = [models.Index(fields=["status", "created_at"])]

    def __str__(self) -> str:
        return f"{self.client.name} - {self.created_at:%Y-%m-%d}"


class ContractServiceLine(models.Model):
    class ServiceType(models.TextChoices):
        ONE_OFF = "one_off", _("One-off")
        RECURRING = "recurring", _("Recurring")

    class Recurrence(models.TextChoices):
        MONTHLY = "monthly", _("Monthly")
        BIMONTHLY = "bimonthly", _("Bimonthly")
        QUARTERLY = "quarterly", _("Quarterly")
        SEMIANNUAL = "semiannual", _("Semiannual")
        OTHER = "other", _("Other")

    id = UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    contract = ForeignKey(ClientContract, on_delete=CASCADE, related_name="service_lines")
    service = ForeignKey(ServiceCatalog, on_delete=models.PROTECT, related_name="contract_lines")
    service_type = CharField(max_length=16, choices=ServiceType.choices, default=ServiceType.ONE_OFF)
    recurrence = CharField(max_length=24, choices=Recurrence.choices, blank=True, default="")
    recurrence_other = CharField(max_length=255, blank=True, default="")
    amount = DecimalField(max_digits=12, decimal_places=2)
    starts_on = DateField(null=True, blank=True)
    ends_on = DateField(null=True, blank=True)
    notes = TextField(blank=True, default="")
    sid_code = CharField(max_length=16, unique=True, null=True, blank=True)
    custom_title = CharField(max_length=255, blank=True, default="")
    deliverables = TextField(blank=True, default="")
    sla_days = models.PositiveIntegerField(null=True, blank=True)
    first_due_date = DateField(null=True, blank=True)
    created_at = DateTimeField(auto_now_add=True)
    updated_at = DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Contract Service Line")
        verbose_name_plural = _("Contract Service Lines")
        indexes = [models.Index(fields=["service_type", "recurrence"])]

    def __str__(self) -> str:
        return f"{self.contract_id} - {self.service.name}"


class Project(models.Model):
    class Status(models.TextChoices):
        PLANNED = "planned", _("Planned")
        ACTIVE = "active", _("Active")
        ON_HOLD = "on_hold", _("On Hold")
        COMPLETED = "completed", _("Completed")
        AT_RISK = "at_risk", _("At Risk")

    id = UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    portfolio = ForeignKey(Portfolio, on_delete=CASCADE, related_name="projects")
    client = ForeignKey(
        "clients.Client",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="projects",
    )
    contract_line = ForeignKey(
        ContractServiceLine,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="projects",
    )
    name = CharField(_("Name"), max_length=255, blank=True, default="")
    description = TextField(blank=True, default="")
    status = CharField(max_length=24, choices=Status.choices, default=Status.PLANNED)
    start_date = DateTimeField(null=True, blank=True)
    end_date = DateTimeField(null=True, blank=True)
    actual_start_date = DateTimeField(null=True, blank=True)
    actual_end_date = DateTimeField(null=True, blank=True)
    archived_at = DateTimeField(null=True, blank=True)
    planned_hours = DecimalField(max_digits=12, decimal_places=2, default=0, null=True, blank=True)
    planned_cost = DecimalField(max_digits=14, decimal_places=2, default=0, null=True, blank=True)
    monthly_contracted_hours = DecimalField(max_digits=12, decimal_places=2, default=0, null=True, blank=True)
    created_at = DateTimeField(auto_now_add=True)
    updated_at = DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Project")
        verbose_name_plural = _("Projects")

    def __str__(self) -> str:
        return self.name or str(self.pk)

    @property
    def is_archived(self) -> bool:
        return self.archived_at is not None


class Board(models.Model):
    id = UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    project = ForeignKey(Project, on_delete=CASCADE, related_name="boards")
    name = CharField(_("Name"), max_length=255, blank=True, default="")
    # Status do catalogo que "puxam" tarefas automaticamente para este quadro no projeto.
    pull_status_keys = JSONField(default=list, blank=True)
    created_at = DateTimeField(auto_now_add=True)
    updated_at = DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Board")
        verbose_name_plural = _("Boards")

    def __str__(self) -> str:
        return self.name or str(self.pk)


class BoardGroup(models.Model):
    id = UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    board = ForeignKey(Board, on_delete=CASCADE, related_name="groups")
    name = CharField(_("Name"), max_length=255)
    position = models.PositiveIntegerField(default=1)
    wip_limit = models.PositiveIntegerField(default=1)
    created_at = DateTimeField(auto_now_add=True)
    updated_at = DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Board Group")
        verbose_name_plural = _("Board Groups")
        constraints = [
            UniqueConstraint(
                fields=["board", "position"],
                name="uniq_board_group_position",
            ),
        ]
        indexes = [
            models.Index(fields=["board", "position"]),
        ]

    def __str__(self) -> str:
        return self.name


class TaskStatusDefinition(models.Model):
    """Catalogo configuravel de status de tarefa (validacao em serializers/views)."""

    id = UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    key = CharField(_("Key"), max_length=64, unique=True)
    label = CharField(_("Label"), max_length=255)
    color = CharField(_("Color"), max_length=32, blank=True, default="")
    is_done_like = models.BooleanField(default=False)
    position = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = DateTimeField(auto_now_add=True)
    updated_at = DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Task Status Definition")
        verbose_name_plural = _("Task Status Definitions")
        ordering = ["position", "key"]
        indexes = [
            models.Index(fields=["is_active", "position"]),
        ]

    def __str__(self) -> str:
        return f"{self.key} ({self.label})"


class Task(models.Model):
    class Status(models.TextChoices):
        TODO = "todo", _("Todo")
        IN_PROGRESS = "in_progress", _("In Progress")
        BLOCKED = "blocked", _("Blocked")
        OVERDUE = "overdue", _("Overdue")
        DONE = "done", _("Done")

    class Priority(models.TextChoices):
        LOW = "low", _("Low")
        MEDIUM = "medium", _("Medium")
        HIGH = "high", _("High")
        CRITICAL = "critical", _("Critical")

    id = UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    board = ForeignKey(Board, on_delete=CASCADE, related_name="tasks")
    group = ForeignKey(BoardGroup, on_delete=CASCADE, related_name="tasks")
    parent = ForeignKey(
        "self",
        on_delete=CASCADE,
        null=True,
        blank=True,
        related_name="subtasks",
    )
    number = models.PositiveIntegerField(null=True, blank=True)
    title = CharField(max_length=255)
    description = TextField(blank=True, default="")
    status = CharField(max_length=64, default=Status.TODO)
    priority = CharField(max_length=16, choices=Priority.choices, default=Priority.MEDIUM)
    effort_points = models.DecimalField(max_digits=6, decimal_places=2, default=1)
    assignee = ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_tasks",
    )
    start_date = DateTimeField(null=True, blank=True)
    end_date = DateTimeField(null=True, blank=True)
    archived_at = DateTimeField(null=True, blank=True)
    is_recurring = models.BooleanField(default=False)
    always_in_sprint = models.BooleanField(default=False)
    recurrence_frequency = CharField(
        max_length=16,
        blank=True,
        default="",
        help_text="daily|weekly|biweekly|monthly",
    )
    recurrence_anchor_task = ForeignKey(
        "self",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="recurrence_children",
    )
    created_at = DateTimeField(auto_now_add=True)
    updated_at = DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Task")
        verbose_name_plural = _("Tasks")
        indexes = [
            models.Index(fields=["board", "status"]),
            models.Index(fields=["assignee", "status"]),
            models.Index(fields=["parent"]),
            models.Index(fields=["board", "number"]),
            models.Index(fields=["archived_at"]),
        ]

    def __str__(self) -> str:
        return self.title

    @property
    def is_archived(self) -> bool:
        return self.archived_at is not None


class TaskDependency(models.Model):
    id = UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    task = ForeignKey(Task, on_delete=CASCADE, related_name="dependencies")
    depends_on = ForeignKey(Task, on_delete=CASCADE, related_name="dependents")
    created_at = DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("Task Dependency")
        verbose_name_plural = _("Task Dependencies")
        constraints = [
            UniqueConstraint(
                fields=["task", "depends_on"],
                name="uniq_task_dependency",
            ),
        ]


class TaskComment(models.Model):
    id = UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    task = ForeignKey(Task, on_delete=CASCADE, related_name="comments")
    author = ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=CASCADE,
        related_name="task_comments",
    )
    content = TextField()
    created_at = DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("Task Comment")
        verbose_name_plural = _("Task Comments")


class TaskAttachment(models.Model):
    id = UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    task = ForeignKey(Task, on_delete=CASCADE, related_name="attachments")
    comment = ForeignKey(
        "TaskComment",
        on_delete=CASCADE,
        null=True,
        blank=True,
        related_name="attachments",
    )
    author = ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=CASCADE,
        related_name="task_attachments",
    )
    filename = CharField(max_length=255)
    content_type = CharField(max_length=100, blank=True, default="")
    size_bytes = models.PositiveIntegerField(default=0)
    file = models.FileField(upload_to="task_attachments/%Y/%m/", blank=True, null=True)
    created_at = DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("Task Attachment")
        verbose_name_plural = _("Task Attachments")


class TaskActivity(models.Model):
    id = UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    task = ForeignKey(Task, on_delete=CASCADE, related_name="activities")
    actor = ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=CASCADE,
        related_name="task_activities",
    )
    event_type = CharField(max_length=64)
    summary = TextField(blank=True, default="")
    created_at = DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("Task Activity")
        verbose_name_plural = _("Task Activities")
        indexes = [models.Index(fields=["task", "created_at"])]


class TimeLog(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", _("Active")
        PAUSED = "paused", _("Paused")
        COMPLETED = "completed", _("Completed")
        DELETED = "deleted", _("Deleted")

    id = UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    task = ForeignKey(Task, on_delete=CASCADE, related_name="time_logs")
    user = ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=CASCADE,
        related_name="time_logs",
    )
    status = CharField(max_length=16, choices=Status.choices, default=Status.ACTIVE)
    started_at = DateTimeField()
    current_started_at = DateTimeField(null=True, blank=True)
    ended_at = DateTimeField(null=True, blank=True)
    accumulated_seconds = models.PositiveIntegerField(default=0)
    is_manual = models.BooleanField(default=False)
    source = CharField(max_length=16, default="timer")
    created_at = DateTimeField(auto_now_add=True)
    updated_at = DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Time Log")
        verbose_name_plural = _("Time Logs")
        indexes = [
            models.Index(fields=["task", "status"]),
            models.Index(fields=["user", "status"]),
            models.Index(fields=["created_at"]),
        ]


class Notification(models.Model):
    class Type(models.TextChoices):
        CREATED = "task_created", _("Task Created")
        ASSIGNED = "task_assigned", _("Task Assigned")
        COMPLETED = "task_completed", _("Task Completed")
        OVERDUE = "task_overdue", _("Task Overdue")
        DUE_SOON = "task_due_soon", _("Task Due Soon")
        COMMENTED = "task_commented", _("Task Commented")
        MENTIONED = "task_mentioned", _("Task Mentioned")
        STATUS_CHANGED = "task_status_changed", _("Task Status Changed")
        PRIORITY_CHANGED = "task_priority_changed", _("Task Priority Changed")
        UPDATED = "task_updated", _("Task Updated")
        AGENT_REPORT = "agent_report", _("Agent Report")

    class Channel(models.TextChoices):
        IN_APP = "in_app", _("In App")
        EMAIL = "email", _("Email")

    id = UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=CASCADE,
        related_name="notifications",
    )
    task = ForeignKey(
        Task,
        on_delete=CASCADE,
        related_name="notifications",
        null=True,
        blank=True,
    )
    actor = ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="triggered_notifications",
    )
    type = CharField(max_length=32, choices=Type.choices)
    title = CharField(max_length=255)
    message = TextField(blank=True, default="")
    channel = CharField(max_length=16, choices=Channel.choices, default=Channel.IN_APP)
    metadata = JSONField(default=dict, blank=True)
    is_read = models.BooleanField(default=False)
    read_at = DateTimeField(null=True, blank=True)
    email_sent_at = DateTimeField(null=True, blank=True)
    digest_sent_at = DateTimeField(null=True, blank=True)
    created_at = DateTimeField(auto_now_add=True)
    updated_at = DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Notification")
        verbose_name_plural = _("Notifications")
        indexes = [
            models.Index(fields=["user", "is_read", "created_at"]),
            models.Index(fields=["type", "created_at"]),
            models.Index(fields=["task", "type"]),
            models.Index(fields=["user", "email_sent_at"]),
        ]


class NotificationPreference(models.Model):
    class EmailMode(models.TextChoices):
        OFF = "off", _("Off")
        INSTANT = "instant", _("Instant")
        DAILY = "daily", _("Daily Digest")
        WEEKLY = "weekly", _("Weekly Digest")

    id = UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=CASCADE,
        related_name="notification_preferences",
    )
    event_type = CharField(max_length=32, choices=Notification.Type.choices)
    in_app_enabled = models.BooleanField(default=True)
    email_mode = CharField(max_length=16, choices=EmailMode.choices, default=EmailMode.INSTANT)
    created_at = DateTimeField(auto_now_add=True)
    updated_at = DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Notification Preference")
        verbose_name_plural = _("Notification Preferences")
        constraints = [
            UniqueConstraint(
                fields=["user", "event_type"],
                name="uniq_notification_preference_user_event",
            ),
        ]


class NotificationSubscription(models.Model):
    class TargetType(models.TextChoices):
        TASK = "task", _("Task")
        BOARD = "board", _("Board")

    id = UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=CASCADE,
        related_name="notification_subscriptions",
    )
    target_type = CharField(max_length=16, choices=TargetType.choices)
    target_id = UUIDField()
    created_at = DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("Notification Subscription")
        verbose_name_plural = _("Notification Subscriptions")
        constraints = [
            UniqueConstraint(
                fields=["user", "target_type", "target_id"],
                name="uniq_notification_subscription_target",
            ),
        ]
        indexes = [
            models.Index(fields=["target_type", "target_id"]),
        ]


class NotificationDigestItem(models.Model):
    id = UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    notification = ForeignKey(
        Notification,
        on_delete=CASCADE,
        related_name="digest_items",
    )
    user = ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=CASCADE,
        related_name="notification_digest_items",
    )
    digest_mode = CharField(
        max_length=16,
        choices=NotificationPreference.EmailMode.choices,
        default=NotificationPreference.EmailMode.DAILY,
    )
    scheduled_for = DateTimeField()
    sent_at = DateTimeField(null=True, blank=True)
    created_at = DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("Notification Digest Item")
        verbose_name_plural = _("Notification Digest Items")
        indexes = [
            models.Index(fields=["user", "sent_at", "scheduled_for"]),
        ]


class NotificationDeliveryLog(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", _("Pending")
        SENT = "sent", _("Sent")
        FAILED = "failed", _("Failed")

    id = UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    notification = ForeignKey(
        Notification,
        on_delete=CASCADE,
        related_name="delivery_logs",
        null=True,
        blank=True,
    )
    user = ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=CASCADE,
        related_name="notification_delivery_logs",
    )
    channel = CharField(max_length=16, choices=Notification.Channel.choices)
    status = CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    provider_message_id = CharField(max_length=255, blank=True, default="")
    error = TextField(blank=True, default="")
    created_at = DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("Notification Delivery Log")
        verbose_name_plural = _("Notification Delivery Logs")
        indexes = [
            models.Index(fields=["user", "channel", "created_at"]),
        ]


class NotificationRoutingSettings(models.Model):
    """Singleton: quem recebe e-mails de tarefas concluidas.

    Se completion_recipient_ids estiver vazio, todos os is_staff recebem.
    Se preenchido, apenas esses usuarios (admins master) recebem no lugar do fan-out geral de staff.
    """

    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    completion_recipient_ids = models.JSONField(default=list, blank=True)
    updated_at = DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Notification Routing Settings")
        verbose_name_plural = _("Notification Routing Settings")

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def get_solo(cls) -> "NotificationRoutingSettings":
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class AuditLog(models.Model):
    id = UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    event_type = CharField(max_length=64)
    action = CharField(max_length=32, blank=True, default="")
    entity_type = CharField(max_length=64, blank=True, default="")
    entity_id = CharField(max_length=64, blank=True, default="")
    actor = ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_logs",
    )
    workspace = ForeignKey(
        Workspace,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_logs",
    )
    correlation_id = CharField(max_length=64, blank=True, default="")
    before = JSONField(default=dict, blank=True)
    after = JSONField(default=dict, blank=True)
    metadata = JSONField(default=dict, blank=True)
    created_at = DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("Audit Log")
        verbose_name_plural = _("Audit Logs")
        indexes = [
            models.Index(fields=["event_type", "created_at"]),
            models.Index(fields=["actor", "created_at"]),
            models.Index(fields=["workspace", "created_at"]),
            models.Index(fields=["correlation_id"]),
        ]


class PermissionAssignment(models.Model):
    """Atribuicao explicita por escopo; no maximo uma linha por (workspace, sujeito, escopo, chave)."""

    class Effect(models.TextChoices):
        ALLOW = "allow", _("Allow")
        DENY = "deny", _("Deny")

    workspace = ForeignKey(Workspace, on_delete=CASCADE, related_name="permission_assignments")
    subject = ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=CASCADE,
        related_name="governance_permission_assignments",
    )
    scope_type = CharField(max_length=32)
    scope_id = UUIDField()
    permission_key = CharField(max_length=64)
    effect = CharField(max_length=8, choices=Effect.choices)
    created_at = DateTimeField(auto_now_add=True)
    updated_at = DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Permission assignment")
        verbose_name_plural = _("Permission assignments")
        constraints = [
            UniqueConstraint(
                fields=["workspace", "subject", "scope_type", "scope_id", "permission_key"],
                name="uniq_permission_assignment_scope_key",
            ),
        ]
        indexes = [
            models.Index(fields=["workspace", "subject"]),
            models.Index(fields=["workspace", "scope_type", "scope_id"]),
        ]

    def __str__(self) -> str:
        return f"{self.subject_id} {self.scope_type}/{self.scope_id} {self.permission_key}"


class PermissionBulkPreview(models.Model):
    """Snapshot de preview para aplicacao em lote (story 1.7); nao altera PermissionAssignment ate apply."""

    class Status(models.TextChoices):
        PENDING = "pending", _("Pending")
        APPLIED = "applied", _("Applied")
        EXPIRED = "expired", _("Expired")

    id = UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workspace = ForeignKey(Workspace, on_delete=CASCADE, related_name="permission_bulk_previews")
    created_by = ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=CASCADE,
        related_name="permission_bulk_previews",
    )
    status = CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    expires_at = DateTimeField()
    items_json = JSONField()
    summary_json = JSONField(null=True, blank=True, default=None)
    created_at = DateTimeField(auto_now_add=True)
    updated_at = DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Permission bulk preview")
        verbose_name_plural = _("Permission bulk previews")

    def __str__(self) -> str:
        return f"bulk-preview {self.pk} ({self.status})"


class PermissionConflictResolution(models.Model):
    """Registro de decisao de conflito aplicada (auditoria)."""

    workspace = ForeignKey(Workspace, on_delete=CASCADE, related_name="conflict_resolutions")
    actor = ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=CASCADE,
        related_name="governance_conflict_resolutions",
    )
    option_id = CharField(max_length=64)
    context_summary = TextField(blank=True, default="")
    before_summary = TextField(blank=True, default="")
    after_summary = TextField(blank=True, default="")
    created_at = DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("Permission conflict resolution")
        verbose_name_plural = _("Permission conflict resolutions")


class ClientRequest(models.Model):
    """Pedido externo do cliente via formulario publico."""

    class Status(models.TextChoices):
        NEW = "new", _("New")
        IN_REVIEW = "in_review", _("In Review")
        CONVERTED = "converted", _("Converted")
        REJECTED = "rejected", _("Rejected")

    id = UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    client = ForeignKey(
        "clients.Client",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="requests",
    )
    client_name = CharField(max_length=255)
    contact_name = CharField(max_length=255, blank=True, default="")
    contact_email = CharField(max_length=255, blank=True, default="")
    contact_phone = CharField(max_length=64, blank=True, default="")
    title = CharField(max_length=255)
    description = TextField(blank=True, default="")
    status = CharField(max_length=16, choices=Status.choices, default=Status.NEW)
    client_review_status = CharField(
        max_length=32,
        blank=True,
        default="none",
        help_text="none|awaiting_client|approved|revision_requested",
    )
    client_revision_note = TextField(blank=True, default="")
    client_reviewed_at = DateTimeField(null=True, blank=True)
    converted_task = ForeignKey(
        Task,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="source_client_requests",
    )
    converted_project = ForeignKey(
        Project,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="client_requests",
    )
    metadata = JSONField(default=dict, blank=True)
    created_at = DateTimeField(auto_now_add=True)
    updated_at = DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Client request")
        verbose_name_plural = _("Client requests")
        ordering = ["-created_at"]


class ClientRequestAttachment(models.Model):
    """Anexo (imagem, arquivo ou audio) de um pedido publico do cliente."""

    class Kind(models.TextChoices):
        IMAGE = "image", _("Image")
        FILE = "file", _("File")
        AUDIO = "audio", _("Audio")

    id = UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    client_request = ForeignKey(ClientRequest, on_delete=CASCADE, related_name="attachments")
    kind = CharField(max_length=16, choices=Kind.choices, default=Kind.FILE)
    filename = CharField(max_length=255)
    content_type = CharField(max_length=100, blank=True, default="")
    size_bytes = models.PositiveIntegerField(default=0)
    file = models.FileField(upload_to="client_request_attachments/%Y/%m/")
    created_at = DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = _("Client request attachment")
        verbose_name_plural = _("Client request attachments")
        ordering = ["created_at"]


class AgentDefinition(models.Model):
    """Catalogo de agentes autonomos administrativos (jobs com contrato claro)."""

    id = UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    slug = CharField(max_length=64, unique=True)
    title = CharField(max_length=255)
    description = TextField(blank=True, default="")
    schedule_hint = CharField(max_length=255, blank=True, default="")
    is_enabled = models.BooleanField(default=True)
    created_at = DateTimeField(auto_now_add=True)
    updated_at = DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Agent definition")
        verbose_name_plural = _("Agent definitions")
        ordering = ["title"]

    def __str__(self) -> str:
        return self.title


class AgentRun(models.Model):
    """Historico de execucao de um agente."""

    class Status(models.TextChoices):
        RUNNING = "running", _("Running")
        SUCCESS = "success", _("Success")
        FAILED = "failed", _("Failed")

    id = UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    agent = ForeignKey(AgentDefinition, on_delete=CASCADE, related_name="runs")
    status = CharField(max_length=16, choices=Status.choices, default=Status.RUNNING)
    started_at = DateTimeField(auto_now_add=True)
    finished_at = DateTimeField(null=True, blank=True)
    summary_text = TextField(blank=True, default="")
    report_json = JSONField(default=dict, blank=True)
    correlation_id = CharField(max_length=64, blank=True, default="")
    triggered_by = ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="agent_runs",
    )
    error_message = TextField(blank=True, default="")

    class Meta:
        verbose_name = _("Agent run")
        verbose_name_plural = _("Agent runs")
        ordering = ["-started_at"]
        indexes = [
            models.Index(fields=["agent", "started_at"]),
            models.Index(fields=["status", "started_at"]),
        ]

    def __str__(self) -> str:
        return f"{self.agent.slug} @ {self.started_at} ({self.status})"


class TaskIntakeBatch(models.Model):
    """Lote do imputador: ata anexada + rascunhos para aprovacao."""

    class Status(models.TextChoices):
        PENDING_REVIEW = "pending_review", _("Pending review")
        CONVERTED = "converted", _("Converted")
        DISCARDED = "discarded", _("Discarded")

    id = UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    created_by = ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="task_intake_batches",
    )
    filename = CharField(max_length=512, blank=True, default="")
    ata_file = models.FileField(upload_to="task_intake/%Y/%m/", blank=True, null=True)
    extracted_text = TextField(blank=True, default="")
    suggested_client_name = CharField(max_length=255, blank=True, default="")
    suggested_client = ForeignKey(
        "clients.Client",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="task_intake_batches",
    )
    status = CharField(max_length=24, choices=Status.choices, default=Status.PENDING_REVIEW)
    converted_project = ForeignKey(
        Project,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="task_intake_batches",
    )
    created_at = DateTimeField(auto_now_add=True)
    updated_at = DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Task intake batch")
        verbose_name_plural = _("Task intake batches")
        ordering = ["-created_at"]


class TaskIntakeDraft(models.Model):
    class Status(models.TextChoices):
        PENDING = "pending", _("Pending")
        APPROVED = "approved", _("Approved")
        DISCARDED = "discarded", _("Discarded")
        CONVERTED = "converted", _("Converted")

    id = UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    batch = ForeignKey(TaskIntakeBatch, on_delete=CASCADE, related_name="drafts")
    title = CharField(max_length=255)
    description = TextField(blank=True, default="")
    assignee_hint = CharField(max_length=255, blank=True, default="")
    suggested_assignee = ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="task_intake_drafts",
    )
    suggested_client = ForeignKey(
        "clients.Client",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="task_intake_drafts",
    )
    target_project = ForeignKey(
        Project,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="task_intake_drafts",
    )
    task_status = CharField(max_length=64, blank=True, default="todo")
    priority = CharField(max_length=16, blank=True, default="medium")
    due_date = DateField(null=True, blank=True)
    status = CharField(max_length=16, choices=Status.choices, default=Status.PENDING)
    converted_task = ForeignKey(
        Task,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="source_intake_drafts",
    )
    position = models.PositiveIntegerField(default=0)
    created_at = DateTimeField(auto_now_add=True)
    updated_at = DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Task intake draft")
        verbose_name_plural = _("Task intake drafts")
        ordering = ["position", "created_at"]


class SprintWeek(models.Model):
    """Pasta de sprint (segunda a sexta). Snapshot travavel."""

    id = UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    week_start = models.DateField(db_index=True)
    week_end = models.DateField(db_index=True)
    locked_at = DateTimeField(null=True, blank=True)
    locked_by = ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="locked_sprints",
    )
    created_at = DateTimeField(auto_now_add=True)
    updated_at = DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Sprint week")
        verbose_name_plural = _("Sprint weeks")
        ordering = ["-week_start"]
        constraints = [
            UniqueConstraint(fields=["week_start", "week_end"], name="uniq_sprint_week_range"),
        ]

    def __str__(self) -> str:
        return f"{self.week_start} — {self.week_end}"

    @property
    def is_locked(self) -> bool:
        return self.locked_at is not None


class SprintItem(models.Model):
    """Copia da tarefa na sprint. Depois de travar, nao reflete a tarefa ao vivo."""

    id = UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    sprint = ForeignKey(SprintWeek, on_delete=CASCADE, related_name="items")
    task = ForeignKey(Task, on_delete=models.SET_NULL, null=True, blank=True, related_name="sprint_items")
    assignee = ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="sprint_items",
    )
    title = CharField(max_length=255)
    status = CharField(max_length=64, blank=True, default="")
    start_date = DateTimeField(null=True, blank=True)
    end_date = DateTimeField(null=True, blank=True)
    effort_points = models.PositiveIntegerField(default=0)
    hours_logged = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    project_name = CharField(max_length=255, blank=True, default="")
    client_name = CharField(max_length=255, blank=True, default="")
    priority = CharField(max_length=24, blank=True, default="")
    is_recurring = models.BooleanField(default=False)
    always_in_sprint = models.BooleanField(default=False)
    created_at = DateTimeField(auto_now_add=True)
    updated_at = DateTimeField(auto_now=True)

    class Meta:
        verbose_name = _("Sprint item")
        verbose_name_plural = _("Sprint items")
        ordering = ["assignee_id", "end_date", "title"]
        indexes = [
            models.Index(fields=["sprint", "assignee"], name="sprint_item_assignee_idx"),
        ]
