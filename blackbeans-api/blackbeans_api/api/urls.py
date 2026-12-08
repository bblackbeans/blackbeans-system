from django.urls import path

from blackbeans_api.api.auth_views import AdminToken2FAVerifyView
from blackbeans_api.api.auth_views import AdminTokenObtainPairView
from blackbeans_api.api.auth_views import AdminTokenRefreshView
from blackbeans_api.api.auth_views import Auth2FADisableView
from blackbeans_api.api.auth_views import Auth2FAEnrollConfirmView
from blackbeans_api.api.auth_views import Auth2FAEnrollStartView
from blackbeans_api.api.auth_views import Auth2FASettingsView
from blackbeans_api.api.password_reset_views import PasswordResetConfirmView
from blackbeans_api.api.password_reset_views import PasswordResetRequestView
from blackbeans_api.api.automations_views import AutomationCatalogView
from blackbeans_api.api.automations_views import AutomationDetailView
from blackbeans_api.api.automations_views import AutomationListCreateView
from blackbeans_api.api.automations_views import AutomationRunNowView
from blackbeans_api.api.automations_views import AutomationRunsView
from blackbeans_api.api.agents_views import AgentListView
from blackbeans_api.api.agents_views import AgentRunDetailView
from blackbeans_api.api.agents_views import AgentRunListView
from blackbeans_api.api.agents_views import AgentRunNowView
from blackbeans_api.api.api_tokens_views import MeApiTokenDetailView
from blackbeans_api.api.api_tokens_views import MeApiTokenListCreateView
from blackbeans_api.api.audit_views import AuditDashboardView
from blackbeans_api.api.audit_views import AuditLogsView
from blackbeans_api.api.collaborators_views import AdminCollaboratorDepartmentLinkView
from blackbeans_api.api.collaborators_views import AdminCollaboratorDetailView
from blackbeans_api.api.collaborators_views import AdminCollaboratorListCreateView
from blackbeans_api.api.client_requests_views import AdminHoursDashboardView
from blackbeans_api.api.client_requests_views import ClientRequestConvertView
from blackbeans_api.api.client_requests_views import ClientRequestDetailView
from blackbeans_api.api.client_requests_views import ClientRequestListView
from blackbeans_api.api.client_requests_views import ClientRequestPublicCreateView
from blackbeans_api.api.client_portal_views import ClientPortalAreaView
from blackbeans_api.api.client_portal_views import ClientPortalLoginView
from blackbeans_api.api.client_portal_views import ClientPortalMeView
from blackbeans_api.api.client_portal_views import ClientPortalRequestApproveView
from blackbeans_api.api.client_portal_views import ClientPortalRequestDetailView
from blackbeans_api.api.client_portal_views import ClientPortalRequestListCreateView
from blackbeans_api.api.client_portal_views import ClientPortalRequestRevisionView
from blackbeans_api.api.clients_views import ClientDetailView
from blackbeans_api.api.clients_views import ClientsListCreateView
from blackbeans_api.api.clients_views import ClientStatusToggleView
from blackbeans_api.api.intake_views import TaskIntakeConvertView
from blackbeans_api.api.intake_views import TaskIntakeDetailView
from blackbeans_api.api.intake_views import TaskIntakeDraftCreateView
from blackbeans_api.api.intake_views import TaskIntakeDraftDetailView
from blackbeans_api.api.intake_views import TaskIntakeListCreateView
from blackbeans_api.api.leads_views import LeadCompaniesListCreateView
from blackbeans_api.api.sprints_views import SprintItemDateView
from blackbeans_api.api.sprints_views import SprintWeekDetailView
from blackbeans_api.api.sprints_views import SprintWeekGenerateView
from blackbeans_api.api.sprints_views import SprintWeekListView
from blackbeans_api.api.sprints_views import SprintWeekLockView
from blackbeans_api.api.sprints_views import SprintWeekUnlockView
from blackbeans_api.api.leads_views import LeadCompanyDetailView
from blackbeans_api.api.leads_views import LeadDetailView
from blackbeans_api.api.leads_views import LeadImportDetailView
from blackbeans_api.api.leads_views import LeadImportPreviewView
from blackbeans_api.api.leads_views import LeadImportsListCreateView
from blackbeans_api.api.leads_views import LeadOrigensView
from blackbeans_api.api.leads_views import LeadsListView
from blackbeans_api.api.rdstation_views import RdCompanySyncView
from blackbeans_api.api.rdstation_views import RdHistoryView
from blackbeans_api.api.rdstation_views import RdOAuthCallbackView
from blackbeans_api.api.rdstation_views import RdOAuthDisconnectView
from blackbeans_api.api.rdstation_views import RdOAuthStartView
from blackbeans_api.api.rdstation_views import RdOptionsView
from blackbeans_api.api.rdstation_views import RdSettingsView
from blackbeans_api.api.rdstation_views import RdStatusView
from blackbeans_api.api.rdstation_views import RdSyncCreateView
from blackbeans_api.api.rdstation_views import RdSyncJobDetailView
from blackbeans_api.api.rdstation_views import RdSyncPreviewView
from blackbeans_api.api.rdstation_views import RdWebhookView
from blackbeans_api.api.feedback_views import ProblemReportDetailView
from blackbeans_api.api.feedback_views import ProblemReportFeedbackCreateView
from blackbeans_api.api.feedback_views import ProblemReportsListView
from blackbeans_api.api.feedback_views import ProblemReportsSummaryView
from blackbeans_api.api.crm_views import BillingSettingsView
from blackbeans_api.api.crm_views import ContractDocumentView
from blackbeans_api.api.crm_views import ContractReceivablesGenerateView
from blackbeans_api.api.crm_views import ContractSignatureView
from blackbeans_api.api.crm_views import ContractTemplateDetailView
from blackbeans_api.api.crm_views import ContractTemplateListCreateView
from blackbeans_api.api.crm_views import CrmDashboardView
from blackbeans_api.api.crm_views import ExpenseDetailView
from blackbeans_api.api.crm_views import ExpenseListCreateView
from blackbeans_api.api.crm_views import ReceivableDetailView
from blackbeans_api.api.crm_views import ReceivableListCreateView
from blackbeans_api.api.crm_views import RevenueGoalDetailView
from blackbeans_api.api.crm_views import RevenueGoalListCreateView
from blackbeans_api.api.bpo_views import ContractCancelView
from blackbeans_api.api.bpo_views import ContractConfirmView
from blackbeans_api.api.bpo_views import ContractReactivateView
from blackbeans_api.api.bpo_views import ContractDetailView
from blackbeans_api.api.bpo_views import ContractListCreateView
from blackbeans_api.api.bpo_views import ServiceCatalogDetailView
from blackbeans_api.api.bpo_views import ServiceCatalogListCreateView
from blackbeans_api.api.operations_views import PortfolioDetailView
from blackbeans_api.api.operations_views import PortfolioListCreateView
from blackbeans_api.api.operations_views import BoardListCreateView
from blackbeans_api.api.operations_views import BoardGroupListCreateView
from blackbeans_api.api.operations_views import BoardGroupDetailView
from blackbeans_api.api.operations_views import BoardDetailView
from blackbeans_api.api.operations_views import BoardProgressView
from blackbeans_api.api.notification_views import BoardWatchView
from blackbeans_api.api.notification_views import MeNotificationPreferencesView
from blackbeans_api.api.notification_views import MeNotificationSubscriptionsView
from blackbeans_api.api.notification_views import NotificationRoutingSettingsView
from blackbeans_api.api.notification_views import NotificationUnsubscribeView
from blackbeans_api.api.notification_views import NotificationsReadAllView
from blackbeans_api.api.notification_views import TaskWatchView
from blackbeans_api.api.operations_views import NotificationsDeadlineScanView
from blackbeans_api.api.operations_views import NotificationsListView
from blackbeans_api.api.operations_views import NotificationsUnreadCountView
from blackbeans_api.api.operations_views import NotificationReadView
from blackbeans_api.api.operations_views import ProjectArchiveView
from blackbeans_api.api.operations_views import ProjectUnarchiveView
from blackbeans_api.api.operations_views import TaskActivityView
from blackbeans_api.api.operations_views import TaskArchiveView
from blackbeans_api.api.operations_views import TaskAssigneeView
from blackbeans_api.api.operations_views import TaskAttachmentsView
from blackbeans_api.api.operations_views import TaskCompleteView
from blackbeans_api.api.operations_views import TaskCommentsView
from blackbeans_api.api.operations_views import TaskCommentDetailView
from blackbeans_api.api.operations_views import TaskDependenciesView
from blackbeans_api.api.operations_views import TaskDetailView
from blackbeans_api.api.operations_views import TaskDuplicateView
from blackbeans_api.api.operations_views import TaskListCreateView
from blackbeans_api.api.operations_views import TaskStatusView
from blackbeans_api.api.operations_views import TaskTimePauseView
from blackbeans_api.api.operations_views import TaskTimeResumeView
from blackbeans_api.api.operations_views import TaskTimeStartView
from blackbeans_api.api.operations_views import TaskTimeManualView
from blackbeans_api.api.operations_views import TaskTimeSummariesBatchView
from blackbeans_api.api.operations_views import TaskTimeSummaryView
from blackbeans_api.api.operations_views import TaskUnarchiveView
from blackbeans_api.api.status_views import TaskStatusCatalogView
from blackbeans_api.api.operations_views import TimeLogDetailView
from blackbeans_api.api.operations_views import TimeLogsListView
from blackbeans_api.api.operations_views import MyTasksView
from blackbeans_api.api.operations_views import PortfolioStatsView
from blackbeans_api.api.operations_views import ProjectDetailView
from blackbeans_api.api.operations_views import ProjectListCreateView
from blackbeans_api.api.operations_views import ProjectMetricsView
from blackbeans_api.api.operations_views import ProjectScheduleView
from blackbeans_api.api.operations_views import ProjectStatusView
from blackbeans_api.api.operations_views import ProjectStatsView
from blackbeans_api.api.operations_views import WorkspaceStatsView
from blackbeans_api.api.operations_views import WorkspaceDetailView
from blackbeans_api.api.operations_views import WorkspaceListCreateView
from blackbeans_api.api.collaborators_views import MeCollaboratorProfileView
from blackbeans_api.api.collaborators_views import MeView
from blackbeans_api.api.permissions_views import PermissionAssignmentsView
from blackbeans_api.api.permissions_views import PermissionBulkApplyView
from blackbeans_api.api.permissions_views import PermissionBulkPreviewView
from blackbeans_api.api.permissions_views import PermissionConflictResolvePreviewView
from blackbeans_api.api.permissions_views import PermissionConflictResolveView
from blackbeans_api.api.permissions_views import PermissionsMatrixView
from blackbeans_api.api.system_views import HealthCheckView
from blackbeans_api.api.system_views import InfrastructureHealthView
from blackbeans_api.api.users_views import AdminUserAdminAreaAccessView
from blackbeans_api.api.users_views import AdminUserCollaboratorLinkDetailView
from blackbeans_api.api.users_views import AdminUserCollaboratorLinkView
from blackbeans_api.api.users_views import AdminUserDetailView
from blackbeans_api.api.users_views import AdminUserListCreateView
from blackbeans_api.api.users_views import AdminUserWorkspaceAccessView
from blackbeans_api.api.users_views import AssigneeDirectoryView
from blackbeans_api.api.users_views import MeAdminAreaAccessView
from blackbeans_api.api.users_views import MeAvatarView
from blackbeans_api.api.users_views import MeEmailTestView
from blackbeans_api.api.users_views import MePasswordChangeView
from blackbeans_api.api.users_views import MeWorkspaceAccessView

urlpatterns = [
    path("services", ServiceCatalogListCreateView.as_view(), name="services-list-create"),
    path("services/<uuid:service_id>", ServiceCatalogDetailView.as_view(), name="services-detail"),
    path("crm/settings", BillingSettingsView.as_view(), name="crm-settings"),
    path("crm/dashboard", CrmDashboardView.as_view(), name="crm-dashboard"),
    path("crm/templates", ContractTemplateListCreateView.as_view(), name="crm-templates"),
    path("crm/templates/<uuid:pk>", ContractTemplateDetailView.as_view(), name="crm-template-detail"),
    path("crm/contracts/<uuid:contract_id>/document", ContractDocumentView.as_view(), name="crm-contract-document"),
    path("crm/contracts/<uuid:contract_id>/signatures", ContractSignatureView.as_view(), name="crm-contract-signatures"),
    path(
        "crm/contracts/<uuid:contract_id>/receivables/generate",
        ContractReceivablesGenerateView.as_view(),
        name="crm-contract-receivables-generate",
    ),
    path("crm/receivables", ReceivableListCreateView.as_view(), name="crm-receivables"),
    path("crm/receivables/<uuid:pk>", ReceivableDetailView.as_view(), name="crm-receivable-detail"),
    path("crm/expenses", ExpenseListCreateView.as_view(), name="crm-expenses"),
    path("crm/expenses/<uuid:pk>", ExpenseDetailView.as_view(), name="crm-expense-detail"),
    path("crm/goals", RevenueGoalListCreateView.as_view(), name="crm-goals"),
    path("crm/goals/<uuid:pk>", RevenueGoalDetailView.as_view(), name="crm-goal-detail"),
    path("contracts", ContractListCreateView.as_view(), name="contracts-list-create"),
    path("contracts/<uuid:contract_id>", ContractDetailView.as_view(), name="contracts-detail"),
    path("contracts/<uuid:contract_id>/confirm", ContractConfirmView.as_view(), name="contracts-confirm"),
    path("contracts/<uuid:contract_id>/cancel", ContractCancelView.as_view(), name="contracts-cancel"),
    path("contracts/<uuid:contract_id>/reactivate", ContractReactivateView.as_view(), name="contracts-reactivate"),
    path("clients", ClientsListCreateView.as_view(), name="clients-list-create"),
    path("clients/<uuid:client_id>/status-toggle", ClientStatusToggleView.as_view(), name="clients-status-toggle"),
    path("clients/<uuid:client_id>", ClientDetailView.as_view(), name="clients-detail"),
    path("client-portal/auth/login", ClientPortalLoginView.as_view(), name="client-portal-login"),
    path("client-portal/me", ClientPortalMeView.as_view(), name="client-portal-me"),
    path("client-portal/area", ClientPortalAreaView.as_view(), name="client-portal-area"),
    path("client-portal/requests", ClientPortalRequestListCreateView.as_view(), name="client-portal-requests"),
    path(
        "client-portal/requests/<uuid:request_id>",
        ClientPortalRequestDetailView.as_view(),
        name="client-portal-request-detail",
    ),
    path(
        "client-portal/requests/<uuid:request_id>/approve",
        ClientPortalRequestApproveView.as_view(),
        name="client-portal-request-approve",
    ),
    path(
        "client-portal/requests/<uuid:request_id>/request-revision",
        ClientPortalRequestRevisionView.as_view(),
        name="client-portal-request-revision",
    ),
    path("client-requests", ClientRequestListView.as_view(), name="client-requests-list"),
    path("client-requests/public", ClientRequestPublicCreateView.as_view(), name="client-requests-public"),
    path(
        "client-requests/<uuid:request_id>",
        ClientRequestDetailView.as_view(),
        name="client-requests-detail",
    ),
    path(
        "client-requests/<uuid:request_id>/convert",
        ClientRequestConvertView.as_view(),
        name="client-requests-convert",
    ),
    path("admin/hours-dashboard", AdminHoursDashboardView.as_view(), name="admin-hours-dashboard"),
    path("workspaces", WorkspaceListCreateView.as_view(), name="workspaces-list-create"),
    path("workspaces/<uuid:workspace_id>", WorkspaceDetailView.as_view(), name="workspaces-detail"),
    path("workspaces/<uuid:workspace_id>/stats", WorkspaceStatsView.as_view(), name="workspaces-stats"),
    path("portfolios", PortfolioListCreateView.as_view(), name="portfolios-list-create"),
    path("portfolios/<uuid:portfolio_id>", PortfolioDetailView.as_view(), name="portfolios-detail"),
    path("portfolios/<uuid:portfolio_id>/stats", PortfolioStatsView.as_view(), name="portfolios-stats"),
    path("projects", ProjectListCreateView.as_view(), name="projects-list-create"),
    path("boards", BoardListCreateView.as_view(), name="boards-list-create"),
    path("boards/<uuid:board_id>", BoardDetailView.as_view(), name="boards-detail"),
    path("boards/<uuid:board_id>/groups", BoardGroupListCreateView.as_view(), name="boards-groups-list-create"),
    path("boards/<uuid:board_id>/progress", BoardProgressView.as_view(), name="boards-progress"),
    path("groups/<uuid:group_id>", BoardGroupDetailView.as_view(), name="groups-detail"),
    path("tasks", TaskListCreateView.as_view(), name="tasks-list-create"),
    path("tasks/time-summaries", TaskTimeSummariesBatchView.as_view(), name="tasks-time-summaries-batch"),
    path("tasks/<uuid:task_id>", TaskDetailView.as_view(), name="tasks-detail"),
    path("tasks/<uuid:task_id>/duplicate", TaskDuplicateView.as_view(), name="tasks-duplicate"),
    path("tasks/<uuid:task_id>/archive", TaskArchiveView.as_view(), name="tasks-archive"),
    path("tasks/<uuid:task_id>/unarchive", TaskUnarchiveView.as_view(), name="tasks-unarchive"),
    path("tasks/<uuid:task_id>/assignee", TaskAssigneeView.as_view(), name="tasks-assignee"),
    path("tasks/<uuid:task_id>/dependencies", TaskDependenciesView.as_view(), name="tasks-dependencies"),
    path("tasks/<uuid:task_id>/status", TaskStatusView.as_view(), name="tasks-status"),
    path("tasks/<uuid:task_id>/time/start", TaskTimeStartView.as_view(), name="tasks-time-start"),
    path("tasks/<uuid:task_id>/time/pause", TaskTimePauseView.as_view(), name="tasks-time-pause"),
    path("tasks/<uuid:task_id>/time/resume", TaskTimeResumeView.as_view(), name="tasks-time-resume"),
    path("tasks/<uuid:task_id>/time/manual", TaskTimeManualView.as_view(), name="tasks-time-manual"),
    path("tasks/<uuid:task_id>/complete", TaskCompleteView.as_view(), name="tasks-complete"),
    path("tasks/<uuid:task_id>/time-summary", TaskTimeSummaryView.as_view(), name="tasks-time-summary"),
    path("task-statuses", TaskStatusCatalogView.as_view(), name="task-statuses"),
    path("tasks/<uuid:task_id>/comments", TaskCommentsView.as_view(), name="tasks-comments"),
    path("tasks/<uuid:task_id>/comments/<uuid:comment_id>", TaskCommentDetailView.as_view(), name="tasks-comments-detail"),
    path("tasks/<uuid:task_id>/attachments", TaskAttachmentsView.as_view(), name="tasks-attachments"),
    path("tasks/<uuid:task_id>/activity", TaskActivityView.as_view(), name="tasks-activity"),
    path("time-logs", TimeLogsListView.as_view(), name="time-logs-list"),
    path("time-logs/<uuid:time_log_id>", TimeLogDetailView.as_view(), name="time-logs-detail"),
    path("my-tasks", MyTasksView.as_view(), name="my-tasks"),
    path("notifications", NotificationsListView.as_view(), name="notifications-list"),
    path("notifications/routing", NotificationRoutingSettingsView.as_view(), name="notifications-routing"),
    path("notifications/unread-count", NotificationsUnreadCountView.as_view(), name="notifications-unread-count"),
    path("notifications/read-all", NotificationsReadAllView.as_view(), name="notifications-read-all"),
    path("notifications/unsubscribe", NotificationUnsubscribeView.as_view(), name="notifications-unsubscribe"),
    path("notifications/<uuid:notification_id>/read", NotificationReadView.as_view(), name="notifications-read"),
    path("notifications/deadline-scan", NotificationsDeadlineScanView.as_view(), name="notifications-deadline-scan"),
    path("automations", AutomationListCreateView.as_view(), name="automations-list"),
    path("automations/catalog", AutomationCatalogView.as_view(), name="automations-catalog"),
    path("automations/runs", AutomationRunsView.as_view(), name="automations-runs-all"),
    path("automations/<uuid:automation_id>", AutomationDetailView.as_view(), name="automations-detail"),
    path("automations/<uuid:automation_id>/runs", AutomationRunsView.as_view(), name="automations-runs"),
    path("automations/<uuid:automation_id>/run", AutomationRunNowView.as_view(), name="automations-run-now"),
    path("agents", AgentListView.as_view(), name="agents-list"),
    path("agents/<slug:slug>/runs", AgentRunListView.as_view(), name="agents-runs"),
    path("agents/<slug:slug>/runs/<uuid:run_id>", AgentRunDetailView.as_view(), name="agents-run-detail"),
    path("agents/<slug:slug>/run", AgentRunNowView.as_view(), name="agents-run-now"),
    path("me/notification-preferences", MeNotificationPreferencesView.as_view(), name="me-notification-preferences"),
    path(
        "me/notification-subscriptions",
        MeNotificationSubscriptionsView.as_view(),
        name="me-notification-subscriptions",
    ),
    path("tasks/<uuid:task_id>/watch", TaskWatchView.as_view(), name="tasks-watch"),
    path("boards/<uuid:board_id>/watch", BoardWatchView.as_view(), name="boards-watch"),
    path("projects/<uuid:project_id>", ProjectDetailView.as_view(), name="projects-detail"),
    path("projects/<uuid:project_id>/archive", ProjectArchiveView.as_view(), name="projects-archive"),
    path("projects/<uuid:project_id>/unarchive", ProjectUnarchiveView.as_view(), name="projects-unarchive"),
    path("projects/<uuid:project_id>/status", ProjectStatusView.as_view(), name="projects-status"),
    path("projects/<uuid:project_id>/schedule", ProjectScheduleView.as_view(), name="projects-schedule"),
    path("projects/<uuid:project_id>/metrics", ProjectMetricsView.as_view(), name="projects-metrics"),
    path("projects/<uuid:project_id>/stats", ProjectStatsView.as_view(), name="projects-stats"),
    path("audit/dashboard", AuditDashboardView.as_view(), name="audit-dashboard"),
    path("audit/logs", AuditLogsView.as_view(), name="audit-logs"),
    path("health", HealthCheckView.as_view(), name="health"),
    path("health/infrastructure", InfrastructureHealthView.as_view(), name="health-infrastructure"),
    path(
        "me/collaborator-profile",
        MeCollaboratorProfileView.as_view(),
        name="me-collaborator-profile",
    ),
    path(
        "me/workspace-access",
        MeWorkspaceAccessView.as_view(),
        name="me-workspace-access",
    ),
    path(
        "me/admin-area-access",
        MeAdminAreaAccessView.as_view(),
        name="me-admin-area-access",
    ),
    path("me", MeView.as_view(), name="me"),
    path("me/avatar", MeAvatarView.as_view(), name="me-avatar"),
    path("me/password", MePasswordChangeView.as_view(), name="me-password"),
    path("me/email-test", MeEmailTestView.as_view(), name="me-email-test"),
    path("me/api-tokens", MeApiTokenListCreateView.as_view(), name="me-api-tokens"),
    path("me/api-tokens/<uuid:token_id>", MeApiTokenDetailView.as_view(), name="me-api-tokens-detail"),
    path("assignees", AssigneeDirectoryView.as_view(), name="assignees-directory"),
    path(
        "permissions/bulk/preview",
        PermissionBulkPreviewView.as_view(),
        name="permissions-bulk-preview",
    ),
    path(
        "permissions/bulk/apply",
        PermissionBulkApplyView.as_view(),
        name="permissions-bulk-apply",
    ),
    path(
        "permissions/conflicts/resolve-preview",
        PermissionConflictResolvePreviewView.as_view(),
        name="permissions-conflicts-resolve-preview",
    ),
    path(
        "permissions/conflicts/resolve",
        PermissionConflictResolveView.as_view(),
        name="permissions-conflicts-resolve",
    ),
    path(
        "permissions/matrix",
        PermissionsMatrixView.as_view(),
        name="permissions-matrix",
    ),
    path(
        "permissions/assignments",
        PermissionAssignmentsView.as_view(),
        name="permissions-assignments",
    ),
    path("auth/tokens", AdminTokenObtainPairView.as_view(), name="auth-token-obtain"),
    path(
        "auth/tokens/2fa/verify",
        AdminToken2FAVerifyView.as_view(),
        name="auth-token-2fa-verify",
    ),
    path(
        "auth/tokens/refresh",
        AdminTokenRefreshView.as_view(),
        name="auth-token-refresh",
    ),
    path(
        "auth/password-reset/request",
        PasswordResetRequestView.as_view(),
        name="auth-password-reset-request",
    ),
    path(
        "auth/password-reset/confirm",
        PasswordResetConfirmView.as_view(),
        name="auth-password-reset-confirm",
    ),
    path("auth/2fa/settings", Auth2FASettingsView.as_view(), name="auth-2fa-settings"),
    path("auth/2fa/enroll/start", Auth2FAEnrollStartView.as_view(), name="auth-2fa-enroll-start"),
    path("auth/2fa/enroll/confirm", Auth2FAEnrollConfirmView.as_view(), name="auth-2fa-enroll-confirm"),
    path("auth/2fa/disable", Auth2FADisableView.as_view(), name="auth-2fa-disable"),
    path(
        "collaborators/<uuid:collaborator_id>/department-links",
        AdminCollaboratorDepartmentLinkView.as_view(),
        name="collaborators-department-links",
    ),
    path(
        "collaborators/<uuid:collaborator_id>",
        AdminCollaboratorDetailView.as_view(),
        name="collaborators-detail",
    ),
    path(
        "collaborators",
        AdminCollaboratorListCreateView.as_view(),
        name="collaborators-list-create",
    ),
    path(
        "users/<int:user_id>/workspace-access",
        AdminUserWorkspaceAccessView.as_view(),
        name="users-workspace-access",
    ),
    path(
        "users/<int:user_id>/admin-area-access",
        AdminUserAdminAreaAccessView.as_view(),
        name="users-admin-area-access",
    ),
    path(
        "users/<int:user_id>/collaborator-links/<uuid:collaborator_id>",
        AdminUserCollaboratorLinkDetailView.as_view(),
        name="users-collaborator-link-detail",
    ),
    path(
        "users/<int:user_id>/collaborator-links",
        AdminUserCollaboratorLinkView.as_view(),
        name="users-collaborator-links",
    ),
    path(
        "users/<int:user_id>",
        AdminUserDetailView.as_view(),
        name="users-detail",
    ),
    path("users", AdminUserListCreateView.as_view(), name="users-list-create"),
    path("problem-reports/feedback", ProblemReportFeedbackCreateView.as_view(), name="problem-reports-feedback"),
    path("problem-reports/summary", ProblemReportsSummaryView.as_view(), name="problem-reports-summary"),
    path("problem-reports/<uuid:report_id>", ProblemReportDetailView.as_view(), name="problem-reports-detail"),
    path("problem-reports", ProblemReportsListView.as_view(), name="problem-reports-list"),
    path("integrations/rdstation/status", RdStatusView.as_view(), name="rdstation-status"),
    path("integrations/rdstation/oauth/start", RdOAuthStartView.as_view(), name="rdstation-oauth-start"),
    path(
        "integrations/rdstation/oauth/callback",
        RdOAuthCallbackView.as_view(),
        name="rdstation-oauth-callback",
    ),
    path(
        "integrations/rdstation/oauth/disconnect",
        RdOAuthDisconnectView.as_view(),
        name="rdstation-oauth-disconnect",
    ),
    path("integrations/rdstation/settings", RdSettingsView.as_view(), name="rdstation-settings"),
    path("integrations/rdstation/options", RdOptionsView.as_view(), name="rdstation-options"),
    path("integrations/rdstation/sync/preview", RdSyncPreviewView.as_view(), name="rdstation-sync-preview"),
    path("integrations/rdstation/sync", RdSyncCreateView.as_view(), name="rdstation-sync-create"),
    path(
        "integrations/rdstation/sync/<uuid:job_id>",
        RdSyncJobDetailView.as_view(),
        name="rdstation-sync-job",
    ),
    path(
        "integrations/rdstation/companies/<uuid:company_id>/sync",
        RdCompanySyncView.as_view(),
        name="rdstation-company-sync",
    ),
    path("integrations/rdstation/history", RdHistoryView.as_view(), name="rdstation-history"),
    path("integrations/rdstation/webhook", RdWebhookView.as_view(), name="rdstation-webhook"),
    path("leads/origens", LeadOrigensView.as_view(), name="leads-origens"),
    path("leads/imports/preview", LeadImportPreviewView.as_view(), name="leads-imports-preview"),
    path("leads/imports/<uuid:import_id>", LeadImportDetailView.as_view(), name="leads-imports-detail"),
    path("leads/imports", LeadImportsListCreateView.as_view(), name="leads-imports"),
    path("leads/companies/<uuid:company_id>", LeadCompanyDetailView.as_view(), name="leads-companies-detail"),
    path("leads/companies", LeadCompaniesListCreateView.as_view(), name="leads-companies"),
    path("leads/<uuid:lead_id>", LeadDetailView.as_view(), name="leads-detail"),
    path("leads", LeadsListView.as_view(), name="leads-list"),
    path("task-intake", TaskIntakeListCreateView.as_view(), name="task-intake-list-create"),
    path(
        "task-intake/<uuid:batch_id>/drafts",
        TaskIntakeDraftCreateView.as_view(),
        name="task-intake-draft-create",
    ),
    path(
        "task-intake/<uuid:batch_id>/drafts/<uuid:draft_id>",
        TaskIntakeDraftDetailView.as_view(),
        name="task-intake-draft-detail",
    ),
    path(
        "task-intake/<uuid:batch_id>/convert",
        TaskIntakeConvertView.as_view(),
        name="task-intake-convert",
    ),
    path("task-intake/<uuid:batch_id>", TaskIntakeDetailView.as_view(), name="task-intake-detail"),
    path("sprints/generate", SprintWeekGenerateView.as_view(), name="sprints-generate"),
    path("sprints/<uuid:sprint_id>/lock", SprintWeekLockView.as_view(), name="sprints-lock"),
    path("sprints/<uuid:sprint_id>/unlock", SprintWeekUnlockView.as_view(), name="sprints-unlock"),
    path(
        "sprints/<uuid:sprint_id>/items/<uuid:item_id>",
        SprintItemDateView.as_view(),
        name="sprints-item-date",
    ),
    path("sprints/<uuid:sprint_id>", SprintWeekDetailView.as_view(), name="sprints-detail"),
    path("sprints", SprintWeekListView.as_view(), name="sprints-list"),
]
