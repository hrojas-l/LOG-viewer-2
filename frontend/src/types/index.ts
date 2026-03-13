// ─── Auth ──────────────────────────────────────────────────────────────────

export interface LoginRequest {
  username: string;
  password: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in: number;
}

export interface User {
  id: string;
  username: string;
  email: string;
  full_name: string | null;
  is_active: boolean;
  is_superuser: boolean;
  created_at: string;
  updated_at: string;
}

// ─── Tenants ───────────────────────────────────────────────────────────────

export type TenantStatus = "active" | "inactive" | "error";

export interface Tenant {
  id: string;
  name: string;
  description: string | null;
  f5_base_url: string | null;
  status: TenantStatus;
  created_at: string;
  updated_at: string;
}

export interface TenantCreate {
  name: string;
  description?: string;
  f5_base_url?: string;
  api_token: string;
  status?: TenantStatus;
}

export interface TenantUpdate {
  name?: string;
  description?: string;
  f5_base_url?: string;
  status?: TenantStatus;
  api_token?: string;
}

export interface TenantListResponse {
  items: Tenant[];
  total: number;
  page: number;
  page_size: number;
}

// ─── F5 Resources ──────────────────────────────────────────────────────────

export interface Namespace {
  name: string;
  display_name: string | null;
}

export interface LoadBalancer {
  name: string;
  namespace: string;
  type: string | null;
}

// ─── Logs ──────────────────────────────────────────────────────────────────

export type LogType = "access" | "audit" | "security";
export type TimeRange = "1h" | "6h" | "24h" | "7d" | "custom";

export interface LogQueryRequest {
  tenant_id: string;
  namespace?: string;
  load_balancer?: string;
  log_type: LogType;
  time_range: TimeRange;
  start_time?: string;
  end_time?: string;
  page?: number;
  page_size?: number;
}

export interface LogEntry {
  timestamp: string | null;
  source_ip: string | null;
  destination: string | null;
  method: string | null;
  url: string | null;
  status_code: number | null;
  bytes_sent: number | null;
  user_agent: string | null;
  namespace: string | null;
  load_balancer: string | null;
  severity: string | null;
  message: string | null;
  raw: Record<string, unknown> | null;
}

export interface LogQueryResponse {
  items: LogEntry[];
  total: number;
  page: number;
  page_size: number;
  tenant_id: string;
  log_type: LogType;
  query_time_ms: number | null;
}

export interface ElasticsearchSendRequest {
  tenant_id: string;
  namespace?: string;
  load_balancer?: string;
  log_type: LogType;
  time_range: TimeRange;
  start_time?: string;
  end_time?: string;
  index_name?: string;
}

export interface ElasticsearchSendResponse {
  success: boolean;
  indexed_count: number;
  index_name: string;
  errors: string[];
}

// ─── Filter State ──────────────────────────────────────────────────────────

export interface LogFilters {
  tenantId: string | null;
  namespace: string | null;
  loadBalancer: string | null;
  logType: LogType;
  timeRange: TimeRange;
  startTime: string | null;
  endTime: string | null;
  page: number;
  pageSize: number;
}
