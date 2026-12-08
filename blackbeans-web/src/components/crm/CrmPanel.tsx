"use client";

import {
  CheckCircleOutlined,
  DeleteOutlined,
  EditOutlined,
  FileTextOutlined,
  PlusOutlined,
  PrinterOutlined,
  ReloadOutlined,
  SafetyCertificateOutlined,
  UndoOutlined,
  UploadOutlined,
} from "@ant-design/icons";
import {
  Alert,
  App,
  Button,
  Card,
  Checkbox,
  Col,
  Descriptions,
  Empty,
  Form,
  Input,
  InputNumber,
  Modal,
  Popconfirm,
  Progress,
  Row,
  Select,
  Space,
  Statistic,
  Table,
  Tag,
  Typography,
} from "antd";
import type { ColumnsType } from "antd/es/table";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import { apiRequest, resolveMediaUrl } from "@/lib/api";

export type CrmSection = "dashboard" | "pipeline" | "documents" | "receivables" | "expenses" | "goals" | "settings";

type ServiceLine = {
  id: string;
  sid_code?: string | null;
  service_id: string;
  service_name: string;
  custom_title?: string;
  service_type: "one_off" | "recurring";
  recurrence?: string;
  amount: string;
};

export type CrmContract = {
  id: string;
  client_id: string;
  client_name: string;
  client_cnpj?: string | null;
  status: string;
  pipeline_stage: string;
  project_code?: string | null;
  emits_invoice: boolean;
  has_iss_retention: boolean;
  has_cbs: boolean;
  emits_debit_note: boolean;
  contract_body: string;
  electronic_acceptance: boolean;
  auth_method: string;
  custom_clauses: string;
  signature_emails: string;
  signed_at?: string | null;
  seal_hash?: string;
  total_amount: string;
  notes?: string;
  created_at?: string;
  service_lines: ServiceLine[];
};

type SignatureEvent = {
  id: string;
  party: "contractor" | "client" | "external";
  signer_name: string;
  signer_doc: string;
  ip_address: string;
  user_agent: string;
  content_hash: string;
  file_url?: string | null;
  file_name?: string | null;
  signed_at: string;
};

type DocumentPayload = {
  contract: CrmContract;
  text: string;
  content_hash: string;
  signatures: SignatureEvent[];
  contractor_signed: boolean;
  company_missing?: string[];
  client_signed: boolean;
};

type Receivable = {
  id: string;
  contract: string;
  line?: string | null;
  due_date: string;
  amount: string;
  status: "pending" | "paid" | "cancelled";
  paid_at?: string | null;
  notes: string;
  client_name: string;
  project_code?: string | null;
  sid_code?: string | null;
  service_name?: string | null;
};

type Expense = {
  id: string;
  date: string;
  description: string;
  category: "variable_cost" | "fixed_expense";
  amount: string;
  contract?: string | null;
  project_code?: string | null;
  client_name?: string | null;
};

type Goal = {
  id: string;
  title: string;
  target: string;
  period_label: string;
  starts_on?: string | null;
  ends_on?: string | null;
  realized?: string;
  percent?: number;
  remaining?: string;
};

type Template = { id: string; name: string; body: string; is_default: boolean; is_active: boolean };

type BillingSettings = {
  tax_rate: string;
  company_name: string;
  company_cnpj: string;
  company_address: string;
  company_representative: string;
};

type Dashboard = {
  tax_rate: string;
  summary: {
    contracted_gross: string;
    contracted_taxes: string;
    contracted_net: string;
    pipeline_gross: string;
    pipeline_count: number;
    projection_total: string;
  };
  dre: {
    revenue: string;
    taxes: string;
    expenses: string;
    expenses_by_category: Record<string, string>;
    result: string;
  };
  receivables: { pending: string; overdue: string; overdue_count: number; paid: string };
  pipeline_stages: Array<{ stage: string; count: number; amount: string }>;
  goals: Goal[];
  by_client: Array<{
    client_id: string;
    client_name: string;
    contracted: string;
    pipeline: string;
    services: Array<{ service_name: string; amount: string }>;
  }>;
  by_service: Array<{ service_id: string; service_name: string; contracted: string; pipeline: string; lines: number }>;
  dre_by_contract: Array<{
    contract_id: string;
    project_code?: string | null;
    client_name: string;
    revenue: string;
    taxes: string;
    costs: string;
    net: string;
    margin: number;
  }>;
};

export const PIPELINE_STAGES: Array<{ value: string; label: string; color: string }> = [
  { value: "prospecting", label: "1. Prospeccao / Briefing", color: "default" },
  { value: "proposal", label: "2. Proposta enviada", color: "blue" },
  { value: "review", label: "3. Revisao pre-assinatura", color: "gold" },
  { value: "signed", label: "4. Contrato assinado", color: "green" },
];

const AUTH_METHODS = [
  "Conta Google / Gmail autenticada + token",
  "Link direto + validacao CPF/CNPJ",
  "E-mail corporativo verificado + token",
  "Certificado digital ICP-Brasil",
];

const PARTY_LABEL: Record<SignatureEvent["party"], string> = {
  contractor: "Contratada",
  client: "Contratante",
  external: "Via externa anexada",
};

const RECEIVABLE_STATUS: Record<Receivable["status"], { label: string; color: string }> = {
  pending: { label: "Pendente", color: "gold" },
  paid: { label: "Pago", color: "green" },
  cancelled: { label: "Cancelado", color: "default" },
};

const EXPENSE_CATEGORY: Record<Expense["category"], string> = {
  variable_cost: "Custo variavel",
  fixed_expense: "Despesa fixa",
};

export function formatBRL(value: string | number | null | undefined): string {
  const num = Number(value ?? 0);
  return (Number.isFinite(num) ? num : 0).toLocaleString("pt-BR", { style: "currency", currency: "BRL" });
}

function formatDateBR(value?: string | null): string {
  if (!value) return "-";
  const [datePart] = value.split("T");
  const [y, m, d] = datePart.split("-");
  if (!y || !m || !d) return value;
  return `${d}/${m}/${y}`;
}

function formatDateTimeBR(value?: string | null): string {
  if (!value) return "-";
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? value : date.toLocaleString("pt-BR");
}

function todayIso(): string {
  const now = new Date();
  const offset = now.getTimezoneOffset() * 60000;
  return new Date(now.getTime() - offset).toISOString().slice(0, 10);
}

function normalizeMoney(value: unknown): string {
  const raw = String(value ?? "").trim();
  if (!raw) return "0.00";
  // "50.000,00" e "50.000" sao formato brasileiro (ponto = milhar); "50000.00" e decimal com ponto.
  const thousandsOnly = /^-?\d{1,3}(\.\d{3})+$/.test(raw.replace(/^R\$\s*/, ""));
  const cleaned = raw.includes(",") || thousandsOnly ? raw.replace(/\./g, "").replace(",", ".") : raw;
  const num = Number(cleaned.replace(/[^\d.-]/g, ""));
  return Number.isFinite(num) ? num.toFixed(2) : "0.00";
}

export function isContracted(contract: Pick<CrmContract, "signed_at" | "status">): boolean {
  if (contract.status === "cancelled") return false;
  return Boolean(contract.signed_at) || contract.status === "active" || contract.status === "closed";
}

function errorText(error: { message?: string; details?: unknown } | undefined, fallback: string): string {
  if (!error) return fallback;
  const details = error.details;
  if (details && typeof details === "object") {
    const first = Object.values(details as Record<string, unknown>)[0];
    if (Array.isArray(first) && first.length) return String(first[0]);
    if (typeof first === "string") return first;
  }
  return error.message || fallback;
}

function printText(title: string, body: string) {
  const win = window.open("", "_blank", "noopener=no,width=900,height=1000");
  if (!win) return;
  const escaped = body.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  win.document.write(
    `<html><head><title>${title}</title></head><body style="font-family:Georgia,serif;padding:32px;white-space:pre-wrap;font-size:13px;line-height:1.5">${escaped}</body></html>`,
  );
  win.document.close();
  win.focus();
  win.print();
}

type Props = {
  token: string | null;
  section: CrmSection;
  canSales: boolean;
  canBilling: boolean;
  documentContractId: string | null;
  onOpenDocument: (contractId: string) => void;
  onEditContract: (contractId: string) => void;
  onNewSale: () => void;
  /** Muda a cada recarga de vendas feita fora do painel (ex.: wizard de venda). */
  refreshSignal?: number;
};

export function CrmPanel(props: Props) {
  const { section } = props;
  if (section === "dashboard") return <DashboardSection {...props} />;
  if (section === "pipeline") return <PipelineSection {...props} />;
  if (section === "documents") return <DocumentsSection {...props} />;
  if (section === "receivables") return <ReceivablesSection {...props} />;
  if (section === "expenses") return <ExpensesSection {...props} />;
  if (section === "goals") return <GoalsSection {...props} />;
  return <SettingsSection {...props} />;
}

function useContracts(token: string | null, refreshSignal?: number) {
  const [contracts, setContracts] = useState<CrmContract[]>([]);
  const [loading, setLoading] = useState(false);
  const load = useCallback(async () => {
    if (!token) return;
    setLoading(true);
    const response = await apiRequest<{ contracts: CrmContract[] }>("/contracts", { token });
    setLoading(false);
    if (response.ok && response.data) setContracts(response.data.contracts);
  }, [token]);
  useEffect(() => {
    queueMicrotask(() => void load());
  }, [load, refreshSignal]);
  return { contracts, loading, reload: load };
}

// ============================================================================ Painel
function DashboardSection({ token }: Props) {
  const { message } = App.useApp();
  const [data, setData] = useState<Dashboard | null>(null);
  const [loading, setLoading] = useState(false);

  const load = useCallback(async () => {
    if (!token) return;
    setLoading(true);
    const response = await apiRequest<Dashboard>("/crm/dashboard", { token });
    setLoading(false);
    if (!response.ok || !response.data) {
      message.error(errorText(response.error, "Falha ao carregar o painel."));
      return;
    }
    setData(response.data);
  }, [message, token]);

  useEffect(() => {
    queueMicrotask(() => void load());
  }, [load]);

  if (!data) return <Card loading={loading} />;
  const ratePct = (Number(data.tax_rate) * 100).toLocaleString("pt-BR", { maximumFractionDigits: 2 });
  const primaryGoal = data.goals[0];
  const maxBar = Math.max(
    Number(data.summary.contracted_gross),
    Number(data.summary.pipeline_gross),
    Number(primaryGoal?.target ?? 0),
    1,
  );

  return (
    <Space orientation="vertical" size={16} style={{ width: "100%" }}>
      <Row justify="end">
        <Button icon={<ReloadOutlined />} onClick={() => void load()} loading={loading}>
          Atualizar
        </Button>
      </Row>
      <Row gutter={[12, 12]}>
        <Col xs={24} sm={12} xl={6}>
          <Card size="small">
            <Statistic title="Contratado (assinado)" value={formatBRL(data.summary.contracted_gross)} />
            <Typography.Text type="secondary">Liquido: {formatBRL(data.summary.contracted_net)}</Typography.Text>
          </Card>
        </Col>
        <Col xs={24} sm={12} xl={6}>
          <Card size="small">
            <Statistic title="Em prospeccao / negociacao" value={formatBRL(data.summary.pipeline_gross)} />
            <Typography.Text type="secondary">{data.summary.pipeline_count} oportunidade(s) abertas</Typography.Text>
          </Card>
        </Col>
        <Col xs={24} sm={12} xl={6}>
          <Card size="small">
            <Statistic title="Projecao (contratado + funil)" value={formatBRL(data.summary.projection_total)} />
            <Typography.Text type="secondary">
              Tributos ({ratePct}%): {formatBRL(data.summary.contracted_taxes)}
            </Typography.Text>
          </Card>
        </Col>
        <Col xs={24} sm={12} xl={6}>
          <Card size="small">
            <Statistic title="A receber" value={formatBRL(data.receivables.pending)} />
            <Typography.Text type={data.receivables.overdue_count ? "danger" : "secondary"}>
              Vencido: {formatBRL(data.receivables.overdue)} ({data.receivables.overdue_count}) · Recebido:{" "}
              {formatBRL(data.receivables.paid)}
            </Typography.Text>
          </Card>
        </Col>
      </Row>

      <Row gutter={[12, 12]}>
        <Col xs={24} lg={14}>
          <Card size="small" title="Contratado x prospeccao x meta">
            <Space orientation="vertical" style={{ width: "100%" }}>
              <BarRow label="Receita contratada" value={data.summary.contracted_gross} max={maxBar} color="#389e0d" />
              <BarRow label="Pipeline em negociacao" value={data.summary.pipeline_gross} max={maxBar} color="#d48806" />
              {primaryGoal ? (
                <BarRow label={`Meta: ${primaryGoal.title}`} value={primaryGoal.target} max={maxBar} color="#1677ff" />
              ) : null}
            </Space>
            <Typography.Title level={5} style={{ marginTop: 16 }}>
              Funil por etapa
            </Typography.Title>
            <Table
              size="small"
              rowKey="stage"
              pagination={false}
              dataSource={data.pipeline_stages.filter((row) => row.stage !== "signed")}
              columns={[
                {
                  title: "Etapa",
                  dataIndex: "stage",
                  render: (v: string) => PIPELINE_STAGES.find((s) => s.value === v)?.label ?? v,
                },
                { title: "Oportunidades", dataIndex: "count", width: 130 },
                { title: "Valor", dataIndex: "amount", width: 160, render: (v: string) => formatBRL(v) },
              ]}
            />
          </Card>
        </Col>
        <Col xs={24} lg={10}>
          <Card size="small" title="DRE geral">
            <Descriptions column={1} size="small" bordered>
              <Descriptions.Item label="Receita contratada">{formatBRL(data.dre.revenue)}</Descriptions.Item>
              <Descriptions.Item label={`(-) Tributos ${ratePct}%`}>{formatBRL(data.dre.taxes)}</Descriptions.Item>
              <Descriptions.Item label="(-) Custos variaveis">
                {formatBRL(data.dre.expenses_by_category.variable_cost ?? "0")}
              </Descriptions.Item>
              <Descriptions.Item label="(-) Despesas fixas">
                {formatBRL(data.dre.expenses_by_category.fixed_expense ?? "0")}
              </Descriptions.Item>
              <Descriptions.Item label={<strong>Resultado</strong>}>
                <Typography.Text strong type={Number(data.dre.result) < 0 ? "danger" : "success"}>
                  {formatBRL(data.dre.result)}
                </Typography.Text>
              </Descriptions.Item>
            </Descriptions>
            <Typography.Title level={5} style={{ marginTop: 16 }}>
              Metas
            </Typography.Title>
            {data.goals.length ? (
              data.goals.map((goal) => <GoalProgress key={goal.id} goal={goal} />)
            ) : (
              <Typography.Text type="secondary">Nenhuma meta cadastrada (aba Metas).</Typography.Text>
            )}
          </Card>
        </Col>
      </Row>

      <Card size="small" title="Faturamento por cliente (valor por servico)">
        <Table
          size="small"
          rowKey="client_id"
          dataSource={data.by_client}
          pagination={{ pageSize: 10 }}
          expandable={{
            rowExpandable: (row) => row.services.length > 0,
            expandedRowRender: (row) => (
              <Table
                size="small"
                rowKey="service_name"
                pagination={false}
                dataSource={row.services}
                columns={[
                  { title: "Servico", dataIndex: "service_name" },
                  { title: "Contratado", dataIndex: "amount", width: 180, render: (v: string) => formatBRL(v) },
                ]}
              />
            ),
          }}
          columns={[
            { title: "Cliente", dataIndex: "client_name" },
            { title: "Contratado", dataIndex: "contracted", width: 180, render: (v: string) => formatBRL(v) },
            { title: "Em negociacao", dataIndex: "pipeline", width: 180, render: (v: string) => formatBRL(v) },
          ]}
        />
      </Card>

      <Row gutter={[12, 12]}>
        <Col xs={24} xl={10}>
          <Card size="small" title="Faturamento por servico">
            <Table
              size="small"
              rowKey="service_id"
              dataSource={data.by_service}
              pagination={{ pageSize: 8 }}
              columns={[
                { title: "Servico", dataIndex: "service_name" },
                { title: "Contratado", dataIndex: "contracted", render: (v: string) => formatBRL(v) },
                { title: "Funil", dataIndex: "pipeline", render: (v: string) => formatBRL(v) },
              ]}
            />
          </Card>
        </Col>
        <Col xs={24} xl={14}>
          <Card size="small" title="DRE por projeto (BB)">
            <Table
              size="small"
              rowKey="contract_id"
              dataSource={data.dre_by_contract}
              pagination={{ pageSize: 8 }}
              scroll={{ x: 760 }}
              columns={[
                { title: "Projeto", dataIndex: "project_code", render: (v: string | null) => v ?? "-" },
                { title: "Cliente", dataIndex: "client_name" },
                { title: "Receita", dataIndex: "revenue", render: (v: string) => formatBRL(v) },
                { title: "Tributos", dataIndex: "taxes", render: (v: string) => formatBRL(v) },
                { title: "Custos", dataIndex: "costs", render: (v: string) => formatBRL(v) },
                {
                  title: "Liquido",
                  dataIndex: "net",
                  render: (v: string) => (
                    <Typography.Text type={Number(v) < 0 ? "danger" : undefined}>{formatBRL(v)}</Typography.Text>
                  ),
                },
                { title: "Margem", dataIndex: "margin", render: (v: number) => `${v.toLocaleString("pt-BR")}%` },
              ]}
            />
          </Card>
        </Col>
      </Row>
    </Space>
  );
}

function BarRow({ label, value, max, color }: { label: string; value: string; max: number; color: string }) {
  const pct = Math.max(0, Math.min(100, (Number(value) / max) * 100));
  return (
    <div>
      <Row justify="space-between">
        <Typography.Text>{label}</Typography.Text>
        <Typography.Text strong>{formatBRL(value)}</Typography.Text>
      </Row>
      <Progress percent={pct} showInfo={false} strokeColor={color} />
    </div>
  );
}

function GoalProgress({ goal }: { goal: Goal }) {
  return (
    <div style={{ marginBottom: 8 }}>
      <Row justify="space-between">
        <Typography.Text strong>
          {goal.title}
          {goal.period_label ? <Typography.Text type="secondary"> ({goal.period_label})</Typography.Text> : null}
        </Typography.Text>
        <Typography.Text type="secondary">
          {formatBRL(goal.realized)} de {formatBRL(goal.target)}
        </Typography.Text>
      </Row>
      <Progress percent={goal.percent ?? 0} size="small" />
    </div>
  );
}

// ============================================================================ Pipeline
function PipelineSection({ token, canSales, onOpenDocument, onEditContract, onNewSale, refreshSignal }: Props) {
  const { message } = App.useApp();
  const { contracts, loading, reload } = useContracts(token, refreshSignal);
  const [search, setSearch] = useState("");

  const visible = useMemo(() => {
    const q = search.trim().toLowerCase();
    return contracts.filter((c) => {
      if (c.status === "cancelled") return false;
      if (!q) return true;
      return (
        c.client_name.toLowerCase().includes(q) ||
        (c.project_code ?? "").toLowerCase().includes(q) ||
        (c.client_cnpj ?? "").includes(q) ||
        c.service_lines.some(
          (l) => (l.sid_code ?? "").toLowerCase().includes(q) || l.service_name.toLowerCase().includes(q),
        )
      );
    });
  }, [contracts, search]);

  // Regra unica: coluna = pipeline_stage; "Contrato assinado" so com assinatura registrada (signed_at).
  const columnOf = (c: CrmContract) => (c.signed_at ? "signed" : c.pipeline_stage === "signed" ? "review" : c.pipeline_stage);

  const moveStage = async (contract: CrmContract, stage: string) => {
    const response = await apiRequest(`/contracts/${contract.id}`, {
      method: "PATCH",
      token,
      body: { pipeline_stage: stage },
    });
    if (!response.ok) {
      message.error(errorText(response.error, "Falha ao mover a oportunidade."));
      return;
    }
    await reload();
  };

  return (
    <Space orientation="vertical" size={12} style={{ width: "100%" }}>
      <Space wrap>
        <Input
          allowClear
          placeholder="Buscar cliente, CNPJ, BB ou SId"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          style={{ width: 300 }}
        />
        <Button icon={<ReloadOutlined />} onClick={() => void reload()} loading={loading}>
          Atualizar
        </Button>
        {canSales ? (
          <Button type="primary" icon={<PlusOutlined />} onClick={onNewSale}>
            Nova oportunidade
          </Button>
        ) : null}
      </Space>
      <div style={{ display: "flex", gap: 12, overflowX: "auto", alignItems: "flex-start", paddingBottom: 8 }}>
        {PIPELINE_STAGES.map((stage) => {
          const items = visible.filter((c) => columnOf(c) === stage.value);
          const total = items.reduce((acc, c) => acc + Number(c.total_amount || 0), 0);
          return (
            <Card
              key={stage.value}
              size="small"
              style={{ minWidth: 290, flex: "1 0 290px" }}
              title={
                <div style={{ padding: "4px 0", lineHeight: 1.3, whiteSpace: "normal" }}>
                  <div>
                    {stage.label} <Tag style={{ marginInlineStart: 4 }}>{items.length}</Tag>
                  </div>
                  <Typography.Text type="secondary" style={{ fontSize: 12, fontWeight: 400 }}>
                    {formatBRL(total)}
                  </Typography.Text>
                </div>
              }
            >
              <Space orientation="vertical" style={{ width: "100%" }}>
                {items.length === 0 ? <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="Vazio" /> : null}
                {items.map((c) => (
                  <Card key={c.id} size="small" type="inner">
                    <Row justify="space-between">
                      <Typography.Text type="secondary" style={{ fontSize: 12 }}>
                        {c.project_code ?? "-"}
                      </Typography.Text>
                      <Typography.Text strong>{formatBRL(c.total_amount)}</Typography.Text>
                    </Row>
                    <Typography.Text strong>{c.client_name}</Typography.Text>
                    <div style={{ margin: "6px 0" }}>
                      {c.service_lines.map((l) => (
                        <Tag key={l.id} style={{ marginBottom: 4 }}>
                          {l.sid_code ?? "SId"}: {l.custom_title || l.service_name}
                        </Tag>
                      ))}
                    </div>
                    {c.status === "active" && !c.signed_at ? (
                      <Tag color="blue" style={{ marginBottom: 4 }}>
                        Ativa · sem assinatura
                      </Tag>
                    ) : null}
                    <Typography.Text type="secondary" style={{ fontSize: 12 }}>
                      {[
                        c.emits_invoice ? "NF" : null,
                        c.has_iss_retention ? "ISS" : null,
                        c.has_cbs ? "CBS" : null,
                        c.emits_debit_note ? "ND" : null,
                      ]
                        .filter(Boolean)
                        .join(" + ") || "Sem NF"}
                    </Typography.Text>
                    {canSales ? (
                      <Space wrap style={{ marginTop: 8 }}>
                        {!c.signed_at ? (
                          <Select
                            size="small"
                            value={c.pipeline_stage}
                            style={{ width: 190 }}
                            onChange={(value) => void moveStage(c, value)}
                            options={PIPELINE_STAGES.filter((s) => s.value !== "signed").map((s) => ({
                              value: s.value,
                              label: s.label,
                            }))}
                          />
                        ) : null}
                        <Button size="small" icon={<SafetyCertificateOutlined />} onClick={() => onOpenDocument(c.id)}>
                          {c.signed_at ? "Contrato" : "Minuta / assinar"}
                        </Button>
                        <Button size="small" icon={<EditOutlined />} onClick={() => onEditContract(c.id)}>
                          Editar
                        </Button>
                      </Space>
                    ) : null}
                  </Card>
                ))}
              </Space>
            </Card>
          );
        })}
      </div>
    </Space>
  );
}

// ============================================================================ Minuta e assinatura
function DocumentsSection({ token, canBilling, documentContractId, onOpenDocument, refreshSignal }: Props) {
  const { message } = App.useApp();
  const { contracts, reload: reloadContracts } = useContracts(token, refreshSignal);
  const [templates, setTemplates] = useState<Template[]>([]);
  const [builtinDefault, setBuiltinDefault] = useState("");
  const [doc, setDoc] = useState<DocumentPayload | null>(null);
  const [draft, setDraft] = useState("");
  const [preview, setPreview] = useState<{ text: string; content_hash: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const [meta, setMeta] = useState({ electronic_acceptance: false, auth_method: "", custom_clauses: "", signature_emails: "" });
  const [contractor, setContractor] = useState({ name: "", doc: "" });
  const [clientSigner, setClientSigner] = useState({ name: "", doc: "" });
  const fileRef = useRef<HTMLInputElement | null>(null);

  const contractId = documentContractId ?? contracts.find((c) => c.status !== "cancelled")?.id ?? null;

  const loadDoc = useCallback(
    async (id: string) => {
      if (!token) return;
      const response = await apiRequest<DocumentPayload>(`/crm/contracts/${id}/document`, { token });
      if (!response.ok || !response.data) {
        message.error(errorText(response.error, "Falha ao carregar a minuta."));
        return;
      }
      const payload = response.data;
      setDoc(payload);
      setPreview(null);
      const c = payload.contract;
      setMeta({
        electronic_acceptance: c.electronic_acceptance,
        auth_method: c.auth_method || AUTH_METHODS[0],
        custom_clauses: c.custom_clauses,
        signature_emails: c.signature_emails,
      });
      setClientSigner((prev) => ({ name: prev.name, doc: prev.doc || c.client_cnpj || "" }));
    },
    [message, token],
  );

  useEffect(() => {
    if (!token) return;
    void (async () => {
      const response = await apiRequest<{ templates: Template[]; builtin_default: string }>("/crm/templates", { token });
      if (response.ok && response.data) {
        setTemplates(response.data.templates.filter((t) => t.is_active));
        setBuiltinDefault(response.data.builtin_default);
      }
    })();
  }, [token]);

  useEffect(() => {
    if (contractId) queueMicrotask(() => void loadDoc(contractId));
  }, [contractId, loadDoc]);

  const defaultBody = templates.find((t) => t.is_default)?.body ?? builtinDefault;
  useEffect(() => {
    if (doc) queueMicrotask(() => setDraft(doc.contract.contract_body || defaultBody));
  }, [doc, defaultBody]);

  const contract = doc?.contract;
  const locked = Boolean(contract?.signed_at);

  const patchContract = async (body: Record<string, unknown>, ok: string) => {
    if (!contract) return false;
    setBusy(true);
    const response = await apiRequest(`/contracts/${contract.id}`, { method: "PATCH", token, body });
    setBusy(false);
    if (!response.ok) {
      message.error(errorText(response.error, "Falha ao salvar."));
      return false;
    }
    message.success(ok);
    await Promise.all([loadDoc(contract.id), reloadContracts()]);
    return true;
  };

  const runPreview = async () => {
    if (!contract) return;
    const response = await apiRequest<{ text: string; content_hash: string }>(
      `/crm/contracts/${contract.id}/document`,
      { method: "POST", token, body: { body: draft } },
    );
    if (response.ok && response.data) setPreview(response.data);
  };

  const sign = async (party: "contractor" | "client") => {
    if (!contract) return;
    const signer = party === "contractor" ? contractor : clientSigner;
    setBusy(true);
    const response = await apiRequest<DocumentPayload & { receivables_created: number }>(
      `/crm/contracts/${contract.id}/signatures`,
      { method: "POST", token, body: { party, signer_name: signer.name, signer_doc: signer.doc } },
    );
    setBusy(false);
    if (!response.ok || !response.data) {
      message.error(errorText(response.error, "Falha ao registrar a assinatura."));
      return;
    }
    message.success(
      party === "client"
        ? `Contrato assinado e selado. ${response.data.receivables_created} cobranca(s) gerada(s).`
        : "Assinatura da contratada registrada.",
    );
    await Promise.all([loadDoc(contract.id), reloadContracts()]);
  };

  const uploadExternal = async () => {
    const file = fileRef.current?.files?.[0];
    if (!contract || !file) {
      message.warning("Selecione o arquivo .pdf ou .p7s assinado.");
      return;
    }
    const form = new FormData();
    form.append("party", "external");
    form.append("file", file);
    setBusy(true);
    const response = await apiRequest(`/crm/contracts/${contract.id}/signatures`, { method: "POST", token, body: form });
    setBusy(false);
    if (!response.ok) {
      message.error(errorText(response.error, "Falha ao anexar a via assinada."));
      return;
    }
    if (fileRef.current) fileRef.current.value = "";
    message.success("Via assinada anexada; contrato marcado como assinado.");
    await Promise.all([loadDoc(contract.id), reloadContracts()]);
  };

  const generateReceivables = async () => {
    if (!contract) return;
    const response = await apiRequest<{ created: Receivable[] }>(`/crm/contracts/${contract.id}/receivables/generate`, {
      method: "POST",
      token,
    });
    if (!response.ok || !response.data) {
      message.error(errorText(response.error, "Falha ao gerar cobrancas."));
      return;
    }
    message.success(
      response.data.created.length
        ? `${response.data.created.length} cobranca(s) criada(s).`
        : "Todos os servicos ja tinham cobrancas.",
    );
  };

  const shownText = preview?.text ?? doc?.text ?? "";
  const shownHash = contract?.seal_hash || preview?.content_hash || doc?.content_hash || "";

  return (
    <Space orientation="vertical" size={12} style={{ width: "100%" }}>
      <Card size="small">
        <Row gutter={[12, 12]} align="middle">
          <Col xs={24} lg={14}>
            <Select
              showSearch
              optionFilterProp="label"
              style={{ width: "100%" }}
              placeholder="Selecione a venda / projeto"
              value={contractId ?? undefined}
              onChange={(value) => onOpenDocument(value)}
              options={contracts
                .filter((c) => c.status !== "cancelled")
                .map((c) => ({
                  value: c.id,
                  label: `${c.project_code ?? "-"} · ${c.client_name} (${c.signed_at ? "assinado" : "pendente"}) — ${formatBRL(c.total_amount)}`,
                }))}
            />
          </Col>
          <Col xs={24} lg={10}>
            <Space wrap>
              {contract?.signed_at ? (
                <Tag color="green" icon={<CheckCircleOutlined />}>
                  Assinado em {formatDateTimeBR(contract.signed_at)}
                </Tag>
              ) : (
                <Tag color="gold">Aguardando assinatura</Tag>
              )}
              <Button icon={<PrinterOutlined />} disabled={!shownText} onClick={() => printText(contract?.project_code ?? "Contrato", `${shownText}\n\nSelo SHA-256: ${shownHash}`)}>
                Imprimir / PDF
              </Button>
              {canBilling && (contract?.signed_at || contract?.status === "active") ? (
                <Button onClick={() => void generateReceivables()}>Gerar cobrancas</Button>
              ) : null}
            </Space>
          </Col>
        </Row>
      </Card>

      {!contract ? (
        <Empty description="Nenhuma venda selecionada." />
      ) : (
        <Row gutter={[12, 12]}>
          <Col xs={24} xl={14}>
            <Card
              size="small"
              title={<Space><FileTextOutlined /> Minuta</Space>}
              extra={
                locked ? (
                  <Tag>Texto congelado na assinatura</Tag>
                ) : (
                  <Space wrap>
                    <Select
                      size="small"
                      placeholder="Aplicar modelo"
                      style={{ width: 200 }}
                      value={null}
                      onChange={(id) => {
                        const tpl = templates.find((t) => t.id === id);
                        if (tpl) setDraft(tpl.body);
                      }}
                      options={templates.map((t) => ({ value: t.id, label: t.name }))}
                    />
                    <Button size="small" onClick={() => void runPreview()}>
                      Pre-visualizar
                    </Button>
                    <Button
                      size="small"
                      type="primary"
                      loading={busy}
                      onClick={() => void patchContract({ contract_body: draft }, "Minuta salva para esta venda.")}
                    >
                      Salvar minuta
                    </Button>
                    <Button
                      size="small"
                      icon={<UndoOutlined />}
                      onClick={() => void patchContract({ contract_body: "" }, "Venda voltou a usar o modelo padrao.")}
                    >
                      Usar padrao
                    </Button>
                  </Space>
                )
              }
            >
              {!locked ? (
                <Input.TextArea
                  value={draft}
                  onChange={(e) => setDraft(e.target.value)}
                  autoSize={{ minRows: 8, maxRows: 16 }}
                  style={{ fontFamily: "monospace", fontSize: 12, marginBottom: 12 }}
                />
              ) : null}
              <div
                style={{
                  whiteSpace: "pre-wrap",
                  fontFamily: "Georgia, serif",
                  fontSize: 13,
                  lineHeight: 1.5,
                  border: "1px solid rgba(128,128,128,0.3)",
                  borderRadius: 6,
                  padding: 16,
                  maxHeight: 520,
                  overflowY: "auto",
                }}
              >
                {shownText}
              </div>
              <Typography.Paragraph type="secondary" copyable={{ text: shownHash }} style={{ marginTop: 8, fontSize: 12 }}>
                {contract.seal_hash ? "Selo SHA-256 (texto + trilha)" : "Hash SHA-256 do texto"}: {shownHash}
              </Typography.Paragraph>
            </Card>
          </Col>
          <Col xs={24} xl={10}>
            <Space orientation="vertical" size={12} style={{ width: "100%" }}>
              {!locked && doc?.company_missing?.length ? (
                <Alert
                  type="warning"
                  showIcon
                  title={`Dados da contratada incompletos na minuta: ${doc.company_missing.join(", ")}.`}
                  description="Preencha em CRM e Faturamento > Configuracao antes de assinar."
                />
              ) : null}
              <Card size="small" title="Validacao pre-assinatura">
                <Space orientation="vertical" style={{ width: "100%" }}>
                  <Checkbox
                    checked={meta.electronic_acceptance}
                    disabled={locked}
                    onChange={(e) => setMeta((m) => ({ ...m, electronic_acceptance: e.target.checked }))}
                  >
                    Aceite eletronico: leitura integral da minuta e concordancia com a formalizacao eletronica
                  </Checkbox>
                  <Select
                    disabled={locked}
                    value={meta.auth_method || undefined}
                    onChange={(value) => setMeta((m) => ({ ...m, auth_method: value }))}
                    options={AUTH_METHODS.map((v) => ({ value: v, label: v }))}
                    placeholder="Metodo de autenticacao"
                  />
                  <Input.TextArea
                    disabled={locked}
                    rows={2}
                    placeholder="Clausulas / ressalvas (entram na minuta)"
                    value={meta.custom_clauses}
                    onChange={(e) => setMeta((m) => ({ ...m, custom_clauses: e.target.value }))}
                  />
                  <Input
                    placeholder="E-mails para envio da via assinada"
                    value={meta.signature_emails}
                    onChange={(e) => setMeta((m) => ({ ...m, signature_emails: e.target.value }))}
                  />
                  <Button loading={busy} onClick={() => void patchContract(locked ? { signature_emails: meta.signature_emails } : meta, "Dados salvos.")}>
                    Salvar validacao
                  </Button>
                </Space>
              </Card>
              <Card size="small" title="Assinaturas">
                <Space orientation="vertical" style={{ width: "100%" }}>
                  <Typography.Text strong>Contratada {doc?.contractor_signed ? <Tag color="green">assinou</Tag> : null}</Typography.Text>
                  <Row gutter={8}>
                    <Col span={12}>
                      <Input disabled={doc?.contractor_signed} placeholder="Nome do signatario" value={contractor.name} onChange={(e) => setContractor((s) => ({ ...s, name: e.target.value }))} />
                    </Col>
                    <Col span={12}>
                      <Input disabled={doc?.contractor_signed} placeholder="CPF / cargo / e-mail" value={contractor.doc} onChange={(e) => setContractor((s) => ({ ...s, doc: e.target.value }))} />
                    </Col>
                  </Row>
                  <Button block loading={busy} disabled={doc?.contractor_signed} onClick={() => void sign("contractor")}>
                    Validar e assinar pela contratada
                  </Button>
                  <Typography.Text strong style={{ marginTop: 8 }}>
                    Contratante {doc?.client_signed ? <Tag color="green">assinou</Tag> : null}
                  </Typography.Text>
                  <Row gutter={8}>
                    <Col span={12}>
                      <Input disabled={locked} placeholder="Nome completo" value={clientSigner.name} onChange={(e) => setClientSigner((s) => ({ ...s, name: e.target.value }))} />
                    </Col>
                    <Col span={12}>
                      <Input disabled={locked} placeholder="CPF / CNPJ" value={clientSigner.doc} onChange={(e) => setClientSigner((s) => ({ ...s, doc: e.target.value }))} />
                    </Col>
                  </Row>
                  <Popconfirm
                    title="Registrar a assinatura do cliente?"
                    description="O contrato fica travado, recebe o selo SHA-256 e as cobrancas sao geradas."
                    disabled={locked}
                    onConfirm={() => void sign("client")}
                  >
                    <Button block type="primary" disabled={locked} loading={busy}>
                      Registrar assinatura do cliente
                    </Button>
                  </Popconfirm>
                  <Typography.Text type="secondary" style={{ marginTop: 8 }}>
                    Ou anexe a via assinada externamente (.pdf / .p7s):
                  </Typography.Text>
                  <Space.Compact style={{ width: "100%" }}>
                    <input ref={fileRef} type="file" accept=".pdf,.p7s" disabled={locked} style={{ flex: 1 }} />
                    <Button icon={<UploadOutlined />} disabled={locked} loading={busy} onClick={() => void uploadExternal()}>
                      Anexar
                    </Button>
                  </Space.Compact>
                </Space>
              </Card>
              <Card size="small" title="Trilha de auditoria">
                {doc?.signatures.length ? (
                  <Space orientation="vertical" style={{ width: "100%" }}>
                    {doc.signatures.map((ev) => (
                      <div key={ev.id} style={{ fontSize: 12 }}>
                        <Typography.Text strong>{PARTY_LABEL[ev.party]}</Typography.Text> — {ev.signer_name}
                        {ev.signer_doc ? ` (${ev.signer_doc})` : ""}
                        <br />
                        <Typography.Text type="secondary">
                          {formatDateTimeBR(ev.signed_at)} · IP {ev.ip_address || "N/D"} · hash {ev.content_hash.slice(0, 16)}…
                        </Typography.Text>
                        {ev.file_url ? (
                          <>
                            <br />
                            <a href={resolveMediaUrl(ev.file_url)} target="_blank" rel="noreferrer">
                              {ev.file_name ?? "arquivo"}
                            </a>
                          </>
                        ) : null}
                      </div>
                    ))}
                  </Space>
                ) : (
                  <Typography.Text type="secondary">Nenhuma assinatura registrada.</Typography.Text>
                )}
              </Card>
            </Space>
          </Col>
        </Row>
      )}
    </Space>
  );
}

// ============================================================================ Cobrancas
function ReceivablesSection({ token, refreshSignal }: Props) {
  const { message } = App.useApp();
  const { contracts } = useContracts(token, refreshSignal);
  const [rows, setRows] = useState<Receivable[]>([]);
  const [loading, setLoading] = useState(false);
  const [statusFilter, setStatusFilter] = useState<string>("pending");
  const [onlyOverdue, setOnlyOverdue] = useState(false);
  const [modalOpen, setModalOpen] = useState(false);
  const [form] = Form.useForm();
  const today = todayIso();

  const load = useCallback(async () => {
    if (!token) return;
    const params = new URLSearchParams();
    if (statusFilter) params.set("status", statusFilter);
    if (onlyOverdue) params.set("overdue", "true");
    setLoading(true);
    const response = await apiRequest<{ receivables: Receivable[] }>(`/crm/receivables?${params.toString()}`, { token });
    setLoading(false);
    if (response.ok && response.data) setRows(response.data.receivables);
    else message.error(errorText(response.error, "Falha ao carregar cobrancas."));
  }, [message, onlyOverdue, statusFilter, token]);

  useEffect(() => {
    queueMicrotask(() => void load());
  }, [load]);

  const update = async (row: Receivable, body: Record<string, unknown>) => {
    const response = await apiRequest(`/crm/receivables/${row.id}`, { method: "PATCH", token, body });
    if (!response.ok) {
      message.error(errorText(response.error, "Falha ao atualizar cobranca."));
      return;
    }
    await load();
  };

  const remove = async (row: Receivable) => {
    const response = await apiRequest(`/crm/receivables/${row.id}`, { method: "DELETE", token });
    if (!response.ok) message.error(errorText(response.error, "Falha ao excluir cobranca."));
    await load();
  };

  const total = rows.reduce((acc, r) => acc + Number(r.amount), 0);
  const selectedContractId = Form.useWatch("contract", form) as string | undefined;
  const selectedContract = contracts.find((c) => c.id === selectedContractId);

  const columns: ColumnsType<Receivable> = [
    {
      title: "Vencimento",
      dataIndex: "due_date",
      width: 120,
      render: (v: string, row) => (
        <Typography.Text type={row.status === "pending" && v < today ? "danger" : undefined}>{formatDateBR(v)}</Typography.Text>
      ),
    },
    { title: "Cliente", dataIndex: "client_name" },
    {
      title: "Projeto / SId",
      render: (_, row) => (
        <Typography.Text style={{ fontSize: 12 }}>
          {row.project_code ?? "-"}
          {row.sid_code ? ` · ${row.sid_code}` : ""}
        </Typography.Text>
      ),
    },
    { title: "Servico", dataIndex: "service_name", render: (v: string | null) => v ?? "-" },
    { title: "Valor", dataIndex: "amount", width: 130, render: (v: string) => formatBRL(v) },
    {
      title: "Status",
      width: 150,
      render: (_, row) => (
        <Space size={4}>
          <Tag color={RECEIVABLE_STATUS[row.status].color}>{RECEIVABLE_STATUS[row.status].label}</Tag>
          {row.status === "pending" && row.due_date < today ? <Tag color="red">Vencida</Tag> : null}
          {row.paid_at ? <Typography.Text type="secondary" style={{ fontSize: 12 }}>{formatDateBR(row.paid_at)}</Typography.Text> : null}
        </Space>
      ),
    },
    {
      title: "Acoes",
      width: 250,
      render: (_, row) => (
        <Space wrap>
          {row.status !== "paid" ? (
            <Button size="small" type="primary" onClick={() => void update(row, { status: "paid" })}>
              Marcar pago
            </Button>
          ) : (
            <Button size="small" onClick={() => void update(row, { status: "pending" })}>
              Reabrir
            </Button>
          )}
          {row.status === "pending" ? (
            <Button size="small" onClick={() => void update(row, { status: "cancelled" })}>
              Cancelar
            </Button>
          ) : null}
          <Popconfirm title="Excluir esta cobranca?" onConfirm={() => void remove(row)}>
            <Button size="small" danger icon={<DeleteOutlined />} />
          </Popconfirm>
        </Space>
      ),
    },
  ];

  return (
    <Card
      size="small"
      title={`Cobrancas e vencimentos — total exibido ${formatBRL(total)}`}
      extra={
        <Space wrap>
          <Select
            value={statusFilter}
            style={{ width: 150 }}
            onChange={setStatusFilter}
            options={[
              { value: "", label: "Todos os status" },
              { value: "pending", label: "Pendentes" },
              { value: "paid", label: "Pagas" },
              { value: "cancelled", label: "Canceladas" },
            ]}
          />
          <Checkbox checked={onlyOverdue} onChange={(e) => setOnlyOverdue(e.target.checked)}>
            Somente vencidas
          </Checkbox>
          <Button icon={<ReloadOutlined />} onClick={() => void load()} />
          <Button
            type="primary"
            icon={<PlusOutlined />}
            onClick={() => {
              form.resetFields();
              form.setFieldsValue({ due_date: today });
              setModalOpen(true);
            }}
          >
            Nova cobranca
          </Button>
        </Space>
      }
    >
      <Table rowKey="id" size="small" loading={loading} dataSource={rows} columns={columns} pagination={{ pageSize: 15 }} scroll={{ x: 1000 }} />
      <Modal
        title="Nova cobranca"
        open={modalOpen}
        onCancel={() => setModalOpen(false)}
        onOk={() => form.submit()}
        okText="Criar"
        destroyOnHidden
      >
        <Form
          form={form}
          layout="vertical"
          onFinish={async (values) => {
            const response = await apiRequest("/crm/receivables", {
              method: "POST",
              token,
              body: {
                contract: values.contract,
                line: values.line || null,
                due_date: values.due_date,
                amount: normalizeMoney(values.amount),
                notes: values.notes ?? "",
              },
            });
            if (!response.ok) {
              message.error(errorText(response.error, "Falha ao criar cobranca."));
              return;
            }
            setModalOpen(false);
            await load();
          }}
        >
          <Form.Item name="contract" label="Venda / projeto" rules={[{ required: true }]}>
            <Select
              showSearch
              optionFilterProp="label"
              onChange={() => form.setFieldValue("line", undefined)}
              options={contracts
                .filter((c) => c.status !== "cancelled")
                .map((c) => ({ value: c.id, label: `${c.project_code ?? "-"} · ${c.client_name}` }))}
            />
          </Form.Item>
          <Form.Item name="line" label="Servico (opcional)">
            <Select
              allowClear
              options={(selectedContract?.service_lines ?? []).map((l) => ({
                value: l.id,
                label: `${l.sid_code ?? "SId"} · ${l.custom_title || l.service_name} (${formatBRL(l.amount)})`,
              }))}
            />
          </Form.Item>
          <Row gutter={12}>
            <Col span={12}>
              <Form.Item name="due_date" label="Vencimento" rules={[{ required: true }]}>
                <Input type="date" />
              </Form.Item>
            </Col>
            <Col span={12}>
              <Form.Item name="amount" label="Valor (R$)" rules={[{ required: true }]}>
                <Input placeholder="0,00" />
              </Form.Item>
            </Col>
          </Row>
          <Form.Item name="notes" label="Observacoes">
            <Input />
          </Form.Item>
        </Form>
      </Modal>
    </Card>
  );
}

// ============================================================================ Despesas
function ExpensesSection({ token, refreshSignal }: Props) {
  const { message } = App.useApp();
  const { contracts } = useContracts(token, refreshSignal);
  const [rows, setRows] = useState<Expense[]>([]);
  const [loading, setLoading] = useState(false);
  const [editing, setEditing] = useState<Expense | "new" | null>(null);
  const [form] = Form.useForm();

  const load = useCallback(async () => {
    if (!token) return;
    setLoading(true);
    const response = await apiRequest<{ expenses: Expense[] }>("/crm/expenses", { token });
    setLoading(false);
    if (response.ok && response.data) setRows(response.data.expenses);
  }, [token]);

  useEffect(() => {
    queueMicrotask(() => void load());
  }, [load]);

  const total = rows.reduce((acc, r) => acc + Number(r.amount), 0);

  return (
    <Card
      size="small"
      title={`Custos e despesas — total ${formatBRL(total)}`}
      extra={
        <Space>
          <Button icon={<ReloadOutlined />} onClick={() => void load()} />
          <Button
            type="primary"
            icon={<PlusOutlined />}
            onClick={() => {
              form.resetFields();
              form.setFieldsValue({ date: todayIso(), category: "variable_cost" });
              setEditing("new");
            }}
          >
            Lancar custo / despesa
          </Button>
        </Space>
      }
    >
      <Alert
        type="info"
        showIcon
        style={{ marginBottom: 12 }}
        title="Custos ligados a um projeto (BB) entram no DRE daquele projeto; os demais entram so no DRE geral."
      />
      <Table
        rowKey="id"
        size="small"
        loading={loading}
        dataSource={rows}
        pagination={{ pageSize: 15 }}
        columns={[
          { title: "Data", dataIndex: "date", width: 110, render: (v: string) => formatDateBR(v) },
          { title: "Descricao", dataIndex: "description" },
          {
            title: "Projeto",
            render: (_, row: Expense) => (row.project_code ? `${row.project_code} · ${row.client_name ?? ""}` : "Geral"),
          },
          { title: "Categoria", dataIndex: "category", render: (v: Expense["category"]) => EXPENSE_CATEGORY[v] },
          {
            title: "Valor",
            dataIndex: "amount",
            width: 130,
            render: (v: string) => <Typography.Text type="danger">-{formatBRL(v)}</Typography.Text>,
          },
          {
            title: "Acoes",
            width: 120,
            render: (_, row: Expense) => (
              <Space>
                <Button
                  size="small"
                  icon={<EditOutlined />}
                  onClick={() => {
                    form.setFieldsValue({ ...row, contract: row.contract ?? undefined });
                    setEditing(row);
                  }}
                />
                <Popconfirm
                  title="Excluir lancamento?"
                  onConfirm={async () => {
                    await apiRequest(`/crm/expenses/${row.id}`, { method: "DELETE", token });
                    await load();
                  }}
                >
                  <Button size="small" danger icon={<DeleteOutlined />} />
                </Popconfirm>
              </Space>
            ),
          },
        ]}
      />
      <Modal
        title={editing === "new" ? "Novo lancamento" : "Editar lancamento"}
        open={editing !== null}
        onCancel={() => setEditing(null)}
        onOk={() => form.submit()}
        destroyOnHidden
      >
        <Form
          form={form}
          layout="vertical"
          onFinish={async (values) => {
            const body = {
              date: values.date,
              description: String(values.description ?? "").trim(),
              category: values.category,
              amount: normalizeMoney(values.amount),
              contract: values.contract || null,
            };
            const isNew = editing === "new";
            const path = isNew ? "/crm/expenses" : `/crm/expenses/${(editing as Expense).id}`;
            const response = await apiRequest(path, { method: isNew ? "POST" : "PATCH", token, body });
            if (!response.ok) {
              message.error(errorText(response.error, "Falha ao salvar lancamento."));
              return;
            }
            setEditing(null);
            await load();
          }}
        >
          <Form.Item name="description" label="Descricao" rules={[{ required: true }]}>
            <Input />
          </Form.Item>
          <Row gutter={12}>
            <Col span={12}>
              <Form.Item name="date" label="Data" rules={[{ required: true }]}>
                <Input type="date" />
              </Form.Item>
            </Col>
            <Col span={12}>
              <Form.Item name="amount" label="Valor (R$)" rules={[{ required: true }]}>
                <Input placeholder="0,00" />
              </Form.Item>
            </Col>
          </Row>
          <Form.Item name="category" label="Categoria" rules={[{ required: true }]}>
            <Select options={Object.entries(EXPENSE_CATEGORY).map(([value, label]) => ({ value, label }))} />
          </Form.Item>
          <Form.Item name="contract" label="Projeto (BB) — opcional">
            <Select
              allowClear
              showSearch
              optionFilterProp="label"
              options={contracts
                .filter((c) => c.status !== "cancelled")
                .map((c) => ({ value: c.id, label: `${c.project_code ?? "-"} · ${c.client_name}` }))}
            />
          </Form.Item>
        </Form>
      </Modal>
    </Card>
  );
}

// ============================================================================ Metas
function GoalsSection({ token }: Props) {
  const { message } = App.useApp();
  const [goals, setGoals] = useState<Goal[]>([]);
  const [open, setOpen] = useState(false);
  const [editing, setEditing] = useState<Goal | null>(null);
  const [form] = Form.useForm();

  const load = useCallback(async () => {
    if (!token) return;
    // o painel ja traz o realizado de cada meta
    const response = await apiRequest<Dashboard>("/crm/dashboard", { token });
    if (response.ok && response.data) setGoals(response.data.goals);
  }, [token]);

  useEffect(() => {
    queueMicrotask(() => void load());
  }, [load]);

  return (
    <Card
      size="small"
      title="Metas de receita contratada"
      extra={
        <Button
          type="primary"
          icon={<PlusOutlined />}
          onClick={() => {
            setEditing(null);
            setOpen(true);
          }}
        >
          Nova meta
        </Button>
      }
    >
      <Typography.Paragraph type="secondary">
        O realizado soma as vendas assinadas (data da assinatura) dentro do periodo da meta. Sem datas, conta tudo.
      </Typography.Paragraph>
      {goals.length === 0 ? <Empty description="Nenhuma meta." /> : null}
      {goals.map((goal) => (
        <Row key={goal.id} gutter={12} align="middle" style={{ marginBottom: 12 }}>
          <Col flex="auto">
            <GoalProgress goal={goal} />
            <Typography.Text type="secondary" style={{ fontSize: 12 }}>
              {goal.starts_on || goal.ends_on
                ? `${formatDateBR(goal.starts_on)} a ${formatDateBR(goal.ends_on)}`
                : "Sem periodo definido"}{" "}
              · faltam {formatBRL(goal.remaining)}
            </Typography.Text>
          </Col>
          <Col>
            <Button
              size="small"
              icon={<EditOutlined />}
              style={{ marginInlineEnd: 6 }}
              onClick={() => {
                setEditing(goal);
                setOpen(true);
              }}
            />
            <Popconfirm
              title="Excluir meta?"
              onConfirm={async () => {
                await apiRequest(`/crm/goals/${goal.id}`, { method: "DELETE", token });
                await load();
              }}
            >
              <Button danger size="small" icon={<DeleteOutlined />} />
            </Popconfirm>
          </Col>
        </Row>
      ))}
      <Modal
        title={editing ? "Editar meta" : "Nova meta"}
        open={open}
        onCancel={() => setOpen(false)}
        onOk={() => form.submit()}
        destroyOnHidden
      >
        <Form
          form={form}
          layout="vertical"
          initialValues={
            editing
              ? {
                  title: editing.title,
                  target: editing.target,
                  period_label: editing.period_label,
                  starts_on: editing.starts_on ?? undefined,
                  ends_on: editing.ends_on ?? undefined,
                }
              : undefined
          }
          onFinish={async (values) => {
            const response = await apiRequest(editing ? `/crm/goals/${editing.id}` : "/crm/goals", {
              method: editing ? "PATCH" : "POST",
              token,
              body: {
                title: values.title,
                target: normalizeMoney(values.target),
                period_label: values.period_label ?? "",
                starts_on: values.starts_on || null,
                ends_on: values.ends_on || null,
              },
            });
            if (!response.ok) {
              message.error(errorText(response.error, "Falha ao salvar meta."));
              return;
            }
            setOpen(false);
            await load();
          }}
        >
          <Form.Item name="title" label="Titulo" rules={[{ required: true }]}>
            <Input placeholder="Ex.: Meta mensal dezembro 2026" />
          </Form.Item>
          <Row gutter={12}>
            <Col span={12}>
              <Form.Item name="target" label="Valor alvo (R$)" rules={[{ required: true }]}>
                <Input placeholder="50.000,00" />
              </Form.Item>
            </Col>
            <Col span={12}>
              <Form.Item name="period_label" label="Rotulo do periodo">
                <Input placeholder="Dez/2026, Q4..." />
              </Form.Item>
            </Col>
            <Col span={12}>
              <Form.Item name="starts_on" label="Inicio">
                <Input type="date" />
              </Form.Item>
            </Col>
            <Col span={12}>
              <Form.Item name="ends_on" label="Fim">
                <Input type="date" />
              </Form.Item>
            </Col>
          </Row>
        </Form>
      </Modal>
    </Card>
  );
}

// ============================================================================ Configuracao
function SettingsSection({ token, canBilling, canSales }: Props) {
  const { message } = App.useApp();
  const [settingsForm] = Form.useForm();
  const [templates, setTemplates] = useState<Template[]>([]);
  const [placeholders, setPlaceholders] = useState<string[]>([]);
  const [builtin, setBuiltin] = useState("");
  const [editing, setEditing] = useState<Template | "new" | null>(null);
  const [tplForm] = Form.useForm();

  const loadTemplates = useCallback(async () => {
    if (!token || !canSales) return;
    const response = await apiRequest<{ templates: Template[]; placeholders: string[]; builtin_default: string }>(
      "/crm/templates",
      { token },
    );
    if (response.ok && response.data) {
      setTemplates(response.data.templates);
      setPlaceholders(response.data.placeholders);
      setBuiltin(response.data.builtin_default);
    }
  }, [canSales, token]);

  useEffect(() => {
    if (!token) return;
    void (async () => {
      const response = await apiRequest<{ settings: BillingSettings }>("/crm/settings", { token });
      if (response.ok && response.data) {
        const s = response.data.settings;
        settingsForm.setFieldsValue({ ...s, tax_rate_pct: Number(s.tax_rate) * 100 });
      }
    })();
    queueMicrotask(() => void loadTemplates());
  }, [loadTemplates, settingsForm, token]);

  return (
    <Row gutter={[12, 12]}>
      <Col xs={24} xl={10}>
        <Card size="small" title="Faturamento e dados da contratada">
          <Form
            form={settingsForm}
            layout="vertical"
            disabled={!canBilling}
            onFinish={async (values) => {
              const response = await apiRequest("/crm/settings", {
                method: "PATCH",
                token,
                body: {
                  tax_rate: (Number(values.tax_rate_pct ?? 0) / 100).toFixed(4),
                  company_name: values.company_name ?? "",
                  company_cnpj: values.company_cnpj ?? "",
                  company_address: values.company_address ?? "",
                  company_representative: values.company_representative ?? "",
                },
              });
              if (!response.ok) {
                message.error(errorText(response.error, "Falha ao salvar configuracao."));
                return;
              }
              message.success("Configuracao salva.");
            }}
          >
            <Form.Item
              name="tax_rate_pct"
              label="Aliquota de tributos sobre o contratado (%)"
              extra="Usada no painel e no DRE (padrao 11,5%)."
              rules={[{ required: true }]}
            >
              <InputNumber min={0} max={99.99} step={0.1} style={{ width: "100%" }} />
            </Form.Item>
            <Form.Item name="company_name" label="Razao social">
              <Input />
            </Form.Item>
            <Form.Item name="company_cnpj" label="CNPJ">
              <Input />
            </Form.Item>
            <Form.Item name="company_address" label="Endereco">
              <Input />
            </Form.Item>
            <Form.Item name="company_representative" label="Representante legal">
              <Input />
            </Form.Item>
            {canBilling ? (
              <Button type="primary" htmlType="submit">
                Salvar
              </Button>
            ) : (
              <Typography.Text type="secondary">Somente leitura (requer a area Faturamento).</Typography.Text>
            )}
          </Form>
        </Card>
      </Col>
      {canSales ? (
        <Col xs={24} xl={14}>
          <Card
            size="small"
            title="Modelos de minuta"
            extra={
              <Button
                type="primary"
                icon={<PlusOutlined />}
                onClick={() => {
                  tplForm.resetFields();
                  tplForm.setFieldsValue({ body: builtin, is_active: true, is_default: templates.length === 0 });
                  setEditing("new");
                }}
              >
                Novo modelo
              </Button>
            }
          >
            <Typography.Paragraph type="secondary" style={{ fontSize: 12 }}>
              Campos disponiveis: {placeholders.join(" ")}
            </Typography.Paragraph>
            <Table
              rowKey="id"
              size="small"
              dataSource={templates}
              pagination={false}
              locale={{ emptyText: "Sem modelos: as vendas usam o modelo embutido do sistema." }}
              columns={[
                { title: "Nome", dataIndex: "name" },
                {
                  title: "Situacao",
                  render: (_, row: Template) => (
                    <Space>
                      {row.is_default ? <Tag color="blue">Padrao</Tag> : null}
                      <Tag color={row.is_active ? "green" : "default"}>{row.is_active ? "Ativo" : "Inativo"}</Tag>
                    </Space>
                  ),
                },
                {
                  title: "Acoes",
                  width: 120,
                  render: (_, row: Template) => (
                    <Space>
                      <Button
                        size="small"
                        icon={<EditOutlined />}
                        onClick={() => {
                          tplForm.setFieldsValue(row);
                          setEditing(row);
                        }}
                      />
                      <Popconfirm
                        title="Excluir modelo?"
                        onConfirm={async () => {
                          await apiRequest(`/crm/templates/${row.id}`, { method: "DELETE", token });
                          await loadTemplates();
                        }}
                      >
                        <Button size="small" danger icon={<DeleteOutlined />} />
                      </Popconfirm>
                    </Space>
                  ),
                },
              ]}
            />
          </Card>
        </Col>
      ) : null}
      <Modal
        title={editing === "new" ? "Novo modelo de minuta" : "Editar modelo"}
        open={editing !== null}
        onCancel={() => setEditing(null)}
        onOk={() => tplForm.submit()}
        width={860}
        destroyOnHidden
      >
        <Form
          form={tplForm}
          layout="vertical"
          onFinish={async (values) => {
            const isNew = editing === "new";
            const path = isNew ? "/crm/templates" : `/crm/templates/${(editing as Template).id}`;
            const response = await apiRequest(path, {
              method: isNew ? "POST" : "PATCH",
              token,
              body: {
                name: values.name,
                body: values.body,
                is_default: Boolean(values.is_default),
                is_active: values.is_active !== false,
              },
            });
            if (!response.ok) {
              message.error(errorText(response.error, "Falha ao salvar modelo."));
              return;
            }
            setEditing(null);
            await loadTemplates();
          }}
        >
          <Form.Item name="name" label="Nome" rules={[{ required: true }]}>
            <Input placeholder="Ex.: Assessoria recorrente (marketing)" />
          </Form.Item>
          <Space>
            <Form.Item name="is_default" valuePropName="checked">
              <Checkbox>Modelo padrao</Checkbox>
            </Form.Item>
            <Form.Item name="is_active" valuePropName="checked">
              <Checkbox>Ativo</Checkbox>
            </Form.Item>
          </Space>
          <Form.Item name="body" label="Texto" rules={[{ required: true }]}>
            <Input.TextArea autoSize={{ minRows: 14, maxRows: 26 }} style={{ fontFamily: "monospace", fontSize: 12 }} />
          </Form.Item>
        </Form>
      </Modal>
    </Row>
  );
}
