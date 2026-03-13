import api from "./api";
import type {
  LoginRequest, TokenResponse, User,
  TenantCreate, TenantUpdate, TenantListResponse, Tenant,
  Namespace, LoadBalancer,
  LogQueryRequest, LogQueryResponse,
  ElasticsearchSendRequest, ElasticsearchSendResponse,
} from "@/types";

// ─── Auth ──────────────────────────────────────────────────────────────────

export const authService = {
  login: async (data: LoginRequest): Promise<TokenResponse> => {
    const res = await api.post<TokenResponse>("/auth/login", data);
    return res.data;
  },
  getMe: async (): Promise<User> => {
    const res = await api.get<User>("/auth/me");
    return res.data;
  },
  logout: async (): Promise<void> => {
    await api.post("/auth/logout");
  },
};

// ─── Tenants ───────────────────────────────────────────────────────────────

export const tenantService = {
  list: async (page = 1, pageSize = 50): Promise<TenantListResponse> => {
    const res = await api.get<TenantListResponse>("/tenants", {
      params: { page, page_size: pageSize },
    });
    return res.data;
  },
  get: async (id: string): Promise<Tenant> => {
    const res = await api.get<Tenant>(`/tenants/${id}`);
    return res.data;
  },
  create: async (data: TenantCreate): Promise<Tenant> => {
    const res = await api.post<Tenant>("/tenants", data);
    return res.data;
  },
  update: async (id: string, data: TenantUpdate): Promise<Tenant> => {
    const res = await api.patch<Tenant>(`/tenants/${id}`, data);
    return res.data;
  },
  delete: async (id: string): Promise<void> => {
    await api.delete(`/tenants/${id}`);
  },
  getNamespaces: async (tenantId: string): Promise<Namespace[]> => {
    const res = await api.get<Namespace[]>(`/tenants/${tenantId}/namespaces`);
    return res.data;
  },
  getLoadBalancers: async (tenantId: string, namespace: string): Promise<LoadBalancer[]> => {
    const res = await api.get<LoadBalancer[]>(
      `/tenants/${tenantId}/namespaces/${namespace}/load-balancers`
    );
    return res.data;
  },
};

// ─── Logs ──────────────────────────────────────────────────────────────────

export const logService = {
  query: async (request: LogQueryRequest): Promise<LogQueryResponse> => {
    const res = await api.post<LogQueryResponse>("/logs/query", request);
    return res.data;
  },
  exportExcel: async (request: LogQueryRequest): Promise<void> => {
    const res = await api.post("/logs/export/excel", request, {
      responseType: "blob",
    });
    const url = window.URL.createObjectURL(new Blob([res.data]));
    const link = document.createElement("a");
    link.href = url;
    const disposition = res.headers["content-disposition"] || "";
    const match = disposition.match(/filename="(.+)"/);
    link.download = match ? match[1] : "f5_logs.xlsx";
    link.click();
    window.URL.revokeObjectURL(url);
  },
  sendToElasticsearch: async (
    request: ElasticsearchSendRequest
  ): Promise<ElasticsearchSendResponse> => {
    const res = await api.post<ElasticsearchSendResponse>("/logs/send/elasticsearch", request);
    return res.data;
  },
};
