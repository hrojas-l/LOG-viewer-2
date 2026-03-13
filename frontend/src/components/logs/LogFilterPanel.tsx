import { useEffect } from "react";
import { Card, Select, DatePicker, Button, Space, Row, Col, Typography } from "antd";
import { SearchOutlined, ClearOutlined, FileExcelOutlined, CloudUploadOutlined } from "@ant-design/icons";
import { useQuery } from "@tanstack/react-query";
import { tenantService } from "@/services";
import { useFilterStore } from "@/store/filterStore";
import type { LogType, TimeRange } from "@/types";
import dayjs from "dayjs";

const { RangePicker } = DatePicker;
const { Text } = Typography;

interface Props {
  onSearch: () => void;
  onExport: () => void;
  onSendES: () => void;
  isSearching?: boolean;
  isExporting?: boolean;
  isSendingES?: boolean;
  hasResults?: boolean;
}

const LOG_TYPE_OPTIONS = [
  { value: "access", label: "Access Logs" },
  { value: "audit", label: "Audit Logs" },
  { value: "security", label: "Security Events" },
];

const TIME_RANGE_OPTIONS = [
  { value: "1h", label: "Last 1 Hour" },
  { value: "6h", label: "Last 6 Hours" },
  { value: "24h", label: "Last 24 Hours" },
  { value: "7d", label: "Last 7 Days" },
  { value: "custom", label: "Custom Range" },
];

export default function LogFilterPanel({
  onSearch, onExport, onSendES,
  isSearching, isExporting, isSendingES, hasResults,
}: Props) {
  const { filters, setFilter, resetFilters } = useFilterStore();

  // Fetch tenants
  const { data: tenantData } = useQuery({
    queryKey: ["tenants"],
    queryFn: () => tenantService.list(),
  });

  // Fetch namespaces when tenant changes
  const { data: namespaces } = useQuery({
    queryKey: ["namespaces", filters.tenantId],
    queryFn: () => tenantService.getNamespaces(filters.tenantId!),
    enabled: !!filters.tenantId,
  });

  // Fetch load balancers when namespace changes
  const { data: loadBalancers } = useQuery({
    queryKey: ["loadBalancers", filters.tenantId, filters.namespace],
    queryFn: () => tenantService.getLoadBalancers(filters.tenantId!, filters.namespace!),
    enabled: !!filters.tenantId && !!filters.namespace,
  });

  // Reset downstream filters when tenant changes
  useEffect(() => {
    setFilter("namespace", null);
    setFilter("loadBalancer", null);
  }, [filters.tenantId]);

  // Reset LB when namespace changes
  useEffect(() => {
    setFilter("loadBalancer", null);
  }, [filters.namespace]);

  return (
    <Card
      style={{
        background: "rgba(255,255,255,0.02)",
        border: "1px solid rgba(255,255,255,0.08)",
        borderRadius: 12,
        marginBottom: 20,
      }}
    >
      <Row gutter={[12, 12]} align="bottom">
        {/* Tenant */}
        <Col xs={24} sm={12} md={6}>
          <Text style={{ display: "block", marginBottom: 4, fontSize: 12, color: "rgba(255,255,255,0.5)" }}>
            TENANT
          </Text>
          <Select
            style={{ width: "100%" }}
            placeholder="Select tenant"
            value={filters.tenantId}
            onChange={(v) => setFilter("tenantId", v)}
            options={(tenantData?.items || []).map((t) => ({
              value: t.id, label: t.name,
            }))}
            allowClear
          />
        </Col>

        {/* Namespace */}
        <Col xs={24} sm={12} md={5}>
          <Text style={{ display: "block", marginBottom: 4, fontSize: 12, color: "rgba(255,255,255,0.5)" }}>
            NAMESPACE
          </Text>
          <Select
            style={{ width: "100%" }}
            placeholder="Select namespace"
            value={filters.namespace}
            onChange={(v) => setFilter("namespace", v)}
            disabled={!filters.tenantId}
            options={(namespaces || []).map((ns) => ({
              value: ns.name, label: ns.display_name || ns.name,
            }))}
            allowClear
          />
        </Col>

        {/* Load Balancer */}
        <Col xs={24} sm={12} md={5}>
          <Text style={{ display: "block", marginBottom: 4, fontSize: 12, color: "rgba(255,255,255,0.5)" }}>
            LOAD BALANCER
          </Text>
          <Select
            style={{ width: "100%" }}
            placeholder="All load balancers"
            value={filters.loadBalancer}
            onChange={(v) => setFilter("loadBalancer", v)}
            disabled={!filters.namespace}
            options={(loadBalancers || []).map((lb) => ({
              value: lb.name, label: lb.name,
            }))}
            allowClear
          />
        </Col>

        {/* Log Type */}
        <Col xs={24} sm={12} md={4}>
          <Text style={{ display: "block", marginBottom: 4, fontSize: 12, color: "rgba(255,255,255,0.5)" }}>
            LOG TYPE
          </Text>
          <Select
            style={{ width: "100%" }}
            value={filters.logType}
            onChange={(v) => setFilter("logType", v as LogType)}
            options={LOG_TYPE_OPTIONS}
          />
        </Col>

        {/* Time Range */}
        <Col xs={24} sm={12} md={4}>
          <Text style={{ display: "block", marginBottom: 4, fontSize: 12, color: "rgba(255,255,255,0.5)" }}>
            TIME RANGE
          </Text>
          <Select
            style={{ width: "100%" }}
            value={filters.timeRange}
            onChange={(v) => setFilter("timeRange", v as TimeRange)}
            options={TIME_RANGE_OPTIONS}
          />
        </Col>

        {/* Custom date range */}
        {filters.timeRange === "custom" && (
          <Col xs={24}>
            <Text style={{ display: "block", marginBottom: 4, fontSize: 12, color: "rgba(255,255,255,0.5)" }}>
              CUSTOM RANGE
            </Text>
            <RangePicker
              showTime
              style={{ width: "100%" }}
              onChange={(vals) => {
                if (vals) {
                  setFilter("startTime", vals[0]?.toISOString() || null);
                  setFilter("endTime", vals[1]?.toISOString() || null);
                } else {
                  setFilter("startTime", null);
                  setFilter("endTime", null);
                }
              }}
            />
          </Col>
        )}

        {/* Action Buttons */}
        <Col xs={24}>
          <Space wrap>
            <Button
              type="primary"
              icon={<SearchOutlined />}
              onClick={onSearch}
              loading={isSearching}
              disabled={!filters.tenantId}
              style={{ background: "#0078ff", borderColor: "#0078ff" }}
            >
              Search Logs
            </Button>

            <Button
              icon={<FileExcelOutlined />}
              onClick={onExport}
              loading={isExporting}
              disabled={!hasResults}
              style={{ borderColor: "#52c41a", color: "#52c41a" }}
            >
              Export to Excel
            </Button>

            <Button
              icon={<CloudUploadOutlined />}
              onClick={onSendES}
              loading={isSendingES}
              disabled={!hasResults}
              style={{ borderColor: "#722ed1", color: "#722ed1" }}
            >
              Send to Elasticsearch
            </Button>

            <Button
              icon={<ClearOutlined />}
              onClick={resetFilters}
              style={{ borderColor: "rgba(255,255,255,0.2)", color: "rgba(255,255,255,0.6)" }}
            >
              Clear Filters
            </Button>
          </Space>
        </Col>
      </Row>
    </Card>
  );
}
