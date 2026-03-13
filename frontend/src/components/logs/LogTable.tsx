import { Table, Tag, Typography, Tooltip, Badge } from "antd";
import type { LogEntry, LogQueryResponse } from "@/types";
import { useFilterStore } from "@/store/filterStore";

interface Props {
  data: LogQueryResponse | undefined;
  isLoading: boolean;
}

const { Text } = Typography;

const STATUS_COLOR = (code: number | null) => {
  if (!code) return "default";
  if (code < 300) return "success";
  if (code < 400) return "processing";
  if (code < 500) return "warning";
  return "error";
};

const SEVERITY_COLOR: Record<string, string> = {
  critical: "red",
  high: "orange",
  medium: "gold",
  low: "blue",
  info: "default",
};

export default function LogTable({ data, isLoading }: Props) {
  const { filters, setPage } = useFilterStore();

  const columns = [
    {
      title: "Timestamp",
      dataIndex: "timestamp",
      key: "timestamp",
      width: 170,
      render: (v: string | null) =>
        v ? (
          <Text style={{ fontSize: 12, fontFamily: "monospace", color: "rgba(255,255,255,0.7)" }}>
            {new Date(v).toLocaleString()}
          </Text>
        ) : "—",
    },
    {
      title: "Source IP",
      dataIndex: "source_ip",
      key: "source_ip",
      width: 130,
      render: (v: string | null) =>
        v ? <Text code style={{ fontSize: 12 }}>{v}</Text> : "—",
    },
    {
      title: "Method",
      dataIndex: "method",
      key: "method",
      width: 80,
      render: (v: string | null) => {
        if (!v) return "—";
        const colors: Record<string, string> = {
          GET: "blue", POST: "green", PUT: "orange", DELETE: "red", PATCH: "purple",
        };
        return <Tag color={colors[v] || "default"} style={{ fontSize: 11 }}>{v}</Tag>;
      },
    },
    {
      title: "URL / Message",
      key: "url",
      ellipsis: true,
      render: (_: any, record: LogEntry) => {
        const display = record.url || record.message || record.destination || "—";
        return (
          <Tooltip title={display}>
            <Text style={{ fontSize: 12, color: "rgba(255,255,255,0.8)" }} ellipsis>
              {display}
            </Text>
          </Tooltip>
        );
      },
    },
    {
      title: "Status",
      dataIndex: "status_code",
      key: "status_code",
      width: 80,
      render: (v: number | null) =>
        v ? <Badge status={STATUS_COLOR(v)} text={<Text style={{ fontSize: 12 }}>{v}</Text>} /> : "—",
    },
    {
      title: "Severity",
      dataIndex: "severity",
      key: "severity",
      width: 90,
      render: (v: string | null) =>
        v ? <Tag color={SEVERITY_COLOR[v.toLowerCase()] || "default"} style={{ fontSize: 11 }}>{v}</Tag> : "—",
    },
    {
      title: "Namespace",
      dataIndex: "namespace",
      key: "namespace",
      width: 120,
      render: (v: string | null) =>
        v ? <Text style={{ fontSize: 11, color: "rgba(255,255,255,0.5)" }}>{v}</Text> : "—",
    },
    {
      title: "Load Balancer",
      dataIndex: "load_balancer",
      key: "load_balancer",
      width: 130,
      render: (v: string | null) =>
        v ? <Text style={{ fontSize: 11, color: "rgba(255,255,255,0.5)" }}>{v}</Text> : "—",
    },
    {
      title: "Bytes",
      dataIndex: "bytes_sent",
      key: "bytes_sent",
      width: 80,
      render: (v: number | null) =>
        v != null ? <Text style={{ fontSize: 11 }}>{v.toLocaleString()}</Text> : "—",
    },
  ];

  return (
    <Table
      columns={columns}
      dataSource={data?.items || []}
      loading={isLoading}
      rowKey={(_, i) => String(i)}
      size="small"
      scroll={{ x: 1200 }}
      style={{
        background: "rgba(255,255,255,0.02)",
        borderRadius: 12,
        border: "1px solid rgba(255,255,255,0.08)",
      }}
      pagination={{
        current: filters.page,
        pageSize: filters.pageSize,
        total: data?.total || 0,
        showSizeChanger: true,
        showTotal: (total, range) => (
          <Text style={{ color: "rgba(255,255,255,0.5)", fontSize: 12 }}>
            {range[0]}-{range[1]} of {total} logs
            {data?.query_time_ms && ` (${data.query_time_ms}ms)`}
          </Text>
        ),
        pageSizeOptions: ["50", "100", "200", "500"],
        onChange: (page, pageSize) => {
          setPage(page);
          useFilterStore.setState((s) => ({ filters: { ...s.filters, pageSize } }));
        },
      }}
      locale={{
        emptyText: (
          <div style={{ padding: "40px 0", textAlign: "center" }}>
            <Text style={{ color: "rgba(255,255,255,0.3)", fontSize: 14 }}>
              Select a tenant and click "Search Logs" to get started
            </Text>
          </div>
        ),
      }}
    />
  );
}
