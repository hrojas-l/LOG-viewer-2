import { useState } from "react";
import { Layout, Menu, Typography, Avatar, Dropdown, Space, Tag } from "antd";
import {
  DashboardOutlined, TeamOutlined, LogoutOutlined,
  ThunderboltOutlined, UserOutlined, SettingOutlined,
} from "@ant-design/icons";
import { useMutation } from "@tanstack/react-query";
import { logService } from "@/services";
import { useAuthStore } from "@/store/authStore";
import { useFilterStore } from "@/store/filterStore";
import LogFilterPanel from "@/components/logs/LogFilterPanel";
import LogTable from "@/components/logs/LogTable";
import TenantManager from "@/components/tenants/TenantManager";
import type { LogQueryRequest, ElasticsearchSendRequest } from "@/types";
import toast from "react-hot-toast";

const { Header, Sider, Content } = Layout;
const { Title, Text } = Typography;

type Page = "dashboard" | "tenants";

export default function DashboardPage() {
  const { user, logout } = useAuthStore();
  const { filters } = useFilterStore();
  const [page, setPage] = useState<Page>("dashboard");
  const [logResults, setLogResults] = useState<any>(undefined);
  const [collapsed, setCollapsed] = useState(false);

  const buildRequest = (): LogQueryRequest => ({
    tenant_id: filters.tenantId!,
    namespace: filters.namespace || undefined,
    load_balancer: filters.loadBalancer || undefined,
    log_type: filters.logType,
    time_range: filters.timeRange,
    start_time: filters.startTime || undefined,
    end_time: filters.endTime || undefined,
    page: filters.page,
    page_size: filters.pageSize,
  });

  const searchMutation = useMutation({
    mutationFn: (req: LogQueryRequest) => logService.query(req),
    onSuccess: (data) => {
      setLogResults(data);
      toast.success(`Found ${data.total.toLocaleString()} logs`);
    },
    onError: (e: any) => toast.error(e?.response?.data?.detail || "Query failed"),
  });

  const exportMutation = useMutation({
    mutationFn: (req: LogQueryRequest) => logService.exportExcel(req),
    onSuccess: () => toast.success("Excel file downloaded!"),
    onError: (e: any) => toast.error(e?.response?.data?.detail || "Export failed"),
  });

  const esMutation = useMutation({
    mutationFn: (req: ElasticsearchSendRequest) => logService.sendToElasticsearch(req),
    onSuccess: (data) => {
      if (data.success) {
        toast.success(`${data.indexed_count} logs sent to ${data.index_name}`);
      } else {
        toast.error(`Partial failure: ${data.errors.length} errors`);
      }
    },
    onError: (e: any) => toast.error(e?.response?.data?.detail || "Elasticsearch error"),
  });

  const menuItems = [
    { key: "dashboard", icon: <DashboardOutlined />, label: "Dashboard" },
    { key: "tenants", icon: <TeamOutlined />, label: "Tenants" },
  ];

  const userMenu = {
    items: [
      { key: "user", label: user?.full_name || user?.username, disabled: true },
      { type: "divider" as const },
      { key: "logout", icon: <LogoutOutlined />, label: "Sign out", danger: true },
    ],
    onClick: ({ key }: { key: string }) => {
      if (key === "logout") { logout(); window.location.href = "/login"; }
    },
  };

  return (
    <Layout style={{ minHeight: "100vh", background: "#060d1f" }}>
      {/* Sidebar */}
      <Sider
        collapsible
        collapsed={collapsed}
        onCollapse={setCollapsed}
        width={220}
        style={{
          background: "rgba(255,255,255,0.02)",
          borderRight: "1px solid rgba(255,255,255,0.06)",
        }}
      >
        <div style={{
          height: 56, display: "flex", alignItems: "center",
          justifyContent: collapsed ? "center" : "flex-start",
          padding: collapsed ? 0 : "0 20px",
          borderBottom: "1px solid rgba(255,255,255,0.06)",
          gap: 10,
        }}>
          <div style={{
            width: 32, height: 32, borderRadius: 8, flexShrink: 0,
            background: "linear-gradient(135deg, #0078ff, #00c6ff)",
            display: "flex", alignItems: "center", justifyContent: "center",
          }}>
            <ThunderboltOutlined style={{ color: "#fff", fontSize: 16 }} />
          </div>
          {!collapsed && (
            <Text strong style={{ color: "#fff", fontSize: 14 }}>XC Log Viewer</Text>
          )}
        </div>

        <Menu
          theme="dark"
          mode="inline"
          selectedKeys={[page]}
          onClick={({ key }) => setPage(key as Page)}
          items={menuItems}
          style={{ background: "transparent", border: "none", marginTop: 8 }}
        />
      </Sider>

      <Layout>
        {/* Header */}
        <Header style={{
          background: "rgba(255,255,255,0.02)",
          borderBottom: "1px solid rgba(255,255,255,0.06)",
          display: "flex", alignItems: "center", justifyContent: "space-between",
          padding: "0 24px", height: 56,
        }}>
          <Title level={5} style={{ margin: 0, color: "#fff" }}>
            {page === "dashboard" ? "Log Explorer" : "Tenant Management"}
          </Title>
          <Space>
            {user?.is_superuser && <Tag color="gold"><SettingOutlined /> Admin</Tag>}
            <Dropdown menu={userMenu} trigger={["click"]}>
              <Space style={{ cursor: "pointer" }}>
                <Avatar size={32} icon={<UserOutlined />} style={{ background: "#0078ff" }} />
                {!collapsed && (
                  <Text style={{ color: "rgba(255,255,255,0.8)", fontSize: 13 }}>
                    {user?.username}
                  </Text>
                )}
              </Space>
            </Dropdown>
          </Space>
        </Header>

        {/* Content */}
        <Content style={{ padding: "20px 24px", overflow: "auto" }}>
          {page === "dashboard" && (
            <>
              <LogFilterPanel
                onSearch={() => searchMutation.mutate(buildRequest())}
                onExport={() => exportMutation.mutate(buildRequest())}
                onSendES={() => esMutation.mutate({
                  tenant_id: filters.tenantId!,
                  namespace: filters.namespace || undefined,
                  load_balancer: filters.loadBalancer || undefined,
                  log_type: filters.logType,
                  time_range: filters.timeRange,
                  start_time: filters.startTime || undefined,
                  end_time: filters.endTime || undefined,
                })}
                isSearching={searchMutation.isPending}
                isExporting={exportMutation.isPending}
                isSendingES={esMutation.isPending}
                hasResults={!!logResults?.total}
              />
              <LogTable data={logResults} isLoading={searchMutation.isPending} />
            </>
          )}
          {page === "tenants" && <TenantManager />}
        </Content>
      </Layout>
    </Layout>
  );
}
