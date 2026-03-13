import { useState } from "react";
import {
  Table, Button, Modal, Form, Input, Select, Space, Tag,
  Popconfirm, Typography, Tooltip
} from "antd";
import {
  PlusOutlined, EditOutlined, DeleteOutlined,
  ApiOutlined, CheckCircleOutlined, StopOutlined
} from "@ant-design/icons";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { tenantService } from "@/services";
import { useAuthStore } from "@/store/authStore";
import type { Tenant, TenantCreate, TenantUpdate } from "@/types";
import toast from "react-hot-toast";

const { Title } = Typography;

const STATUS_COLORS: Record<string, string> = {
  active: "success",
  inactive: "default",
  error: "error",
};

const STATUS_ICONS: Record<string, React.ReactNode> = {
  active: <CheckCircleOutlined />,
  inactive: <StopOutlined />,
  error: <StopOutlined />,
};

interface TenantFormValues {
  name: string;
  description?: string;
  f5_base_url?: string;
  api_token?: string;
  status?: "active" | "inactive" | "error";
}

export default function TenantManager() {
  const qc = useQueryClient();
  const { user } = useAuthStore();
  const isSuperuser = user?.is_superuser ?? false;

  const [modalOpen, setModalOpen] = useState(false);
  const [editingTenant, setEditingTenant] = useState<Tenant | null>(null);
  const [form] = Form.useForm<TenantFormValues>();

  const { data, isLoading } = useQuery({
    queryKey: ["tenants"],
    queryFn: () => tenantService.list(),
  });

  const createMutation = useMutation({
    mutationFn: (d: TenantCreate) => tenantService.create(d),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["tenants"] }); toast.success("Tenant created"); closeModal(); },
    onError: (e: any) => toast.error(e?.response?.data?.detail || "Error creating tenant"),
  });

  const updateMutation = useMutation({
    mutationFn: ({ id, data }: { id: string; data: TenantUpdate }) => tenantService.update(id, data),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["tenants"] }); toast.success("Tenant updated"); closeModal(); },
    onError: (e: any) => toast.error(e?.response?.data?.detail || "Error updating tenant"),
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => tenantService.delete(id),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["tenants"] }); toast.success("Tenant deleted"); },
    onError: (e: any) => toast.error(e?.response?.data?.detail || "Error deleting tenant"),
  });

  const openCreate = () => { setEditingTenant(null); form.resetFields(); setModalOpen(true); };
  const openEdit = (t: Tenant) => { setEditingTenant(t); form.setFieldsValue({ name: t.name, description: t.description || "", f5_base_url: t.f5_base_url || "", status: t.status }); setModalOpen(true); };
  const closeModal = () => { setModalOpen(false); setEditingTenant(null); form.resetFields(); };

  const onFinish = (values: TenantFormValues) => {
    if (editingTenant) {
      updateMutation.mutate({ id: editingTenant.id, data: values });
    } else {
      createMutation.mutate(values as TenantCreate);
    }
  };

  const columns = [
    {
      title: "Name", dataIndex: "name", key: "name",
      render: (name: string) => <strong>{name}</strong>,
    },
    { title: "Description", dataIndex: "description", key: "description", render: (v: string) => v || "—" },
    { title: "F5 Base URL", dataIndex: "f5_base_url", key: "f5_base_url", render: (v: string) => v || "—" },
    {
      title: "Status", dataIndex: "status", key: "status",
      render: (s: string) => (
        <Tag icon={STATUS_ICONS[s]} color={STATUS_COLORS[s]}>{s.toUpperCase()}</Tag>
      ),
    },
    {
      title: "API Token", key: "token",
      render: () => <Tag color="blue"><ApiOutlined /> ••••••••</Tag>,
    },
    {
      title: "Created", dataIndex: "created_at", key: "created_at",
      render: (v: string) => new Date(v).toLocaleDateString(),
    },
    ...(isSuperuser ? [{
      title: "Actions", key: "actions",
      render: (_: any, record: Tenant) => (
        <Space>
          <Tooltip title="Edit">
            <Button size="small" icon={<EditOutlined />} onClick={() => openEdit(record)} />
          </Tooltip>
          <Tooltip title="Delete">
            <Popconfirm title="Delete this tenant?" onConfirm={() => deleteMutation.mutate(record.id)}>
              <Button size="small" danger icon={<DeleteOutlined />} />
            </Popconfirm>
          </Tooltip>
        </Space>
      ),
    }] : []),
  ];

  return (
    <div>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 16 }}>
        <Title level={4} style={{ margin: 0 }}>Tenant Management</Title>
        {isSuperuser && (
          <Button type="primary" icon={<PlusOutlined />} onClick={openCreate}>
            New Tenant
          </Button>
        )}
      </div>

      <Table
        columns={columns}
        dataSource={data?.items || []}
        loading={isLoading}
        rowKey="id"
        pagination={{ total: data?.total, pageSize: 50 }}
      />

      <Modal
        title={editingTenant ? "Edit Tenant" : "New Tenant"}
        open={modalOpen}
        onCancel={closeModal}
        onOk={form.submit}
        confirmLoading={createMutation.isPending || updateMutation.isPending}
        destroyOnClose
      >
        <Form form={form} layout="vertical" onFinish={onFinish}>
          <Form.Item name="name" label="Tenant Name" rules={[{ required: true }]}>
            <Input placeholder="Production F5" />
          </Form.Item>
          <Form.Item name="description" label="Description">
            <Input.TextArea rows={2} placeholder="Description (optional)" />
          </Form.Item>
          <Form.Item name="f5_base_url" label="F5 Base URL">
            <Input placeholder="https://tenant.console.ves.volterra.io" />
          </Form.Item>
          <Form.Item
            name="api_token"
            label="API Token"
            rules={editingTenant ? [] : [{ required: true, message: "API token is required" }]}
          >
            <Input.Password
              placeholder={editingTenant ? "Leave blank to keep current token" : "F5 API Token"}
            />
          </Form.Item>
          <Form.Item name="status" label="Status" initialValue="active">
            <Select options={[
              { value: "active", label: "Active" },
              { value: "inactive", label: "Inactive" },
            ]} />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
}
