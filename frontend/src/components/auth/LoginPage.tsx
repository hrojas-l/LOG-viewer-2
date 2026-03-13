import { useState } from "react";
import { Form, Input, Button, Card, Alert, Typography } from "antd";
import { UserOutlined, LockOutlined, ThunderboltOutlined } from "@ant-design/icons";
import { useNavigate } from "react-router-dom";
import { useMutation } from "@tanstack/react-query";
import { authService } from "@/services";
import { useAuthStore } from "@/store/authStore";
import toast from "react-hot-toast";

const { Title, Text } = Typography;

export default function LoginPage() {
  const navigate = useNavigate();
  const { setTokens, setUser } = useAuthStore();
  const [form] = Form.useForm();

  const loginMutation = useMutation({
    mutationFn: authService.login,
    onSuccess: async (data) => {
      setTokens(data.access_token, data.refresh_token);
      try {
        const user = await authService.getMe();
        setUser(user);
      } catch (_) {}
      toast.success("Welcome back!");
      navigate("/dashboard");
    },
    onError: (err: any) => {
      toast.error(err?.response?.data?.detail || "Login failed");
    },
  });

  return (
    <div style={{
      minHeight: "100vh",
      background: "linear-gradient(135deg, #0a0e27 0%, #0d1b3e 50%, #0a1628 100%)",
      display: "flex",
      alignItems: "center",
      justifyContent: "center",
      padding: "24px",
      position: "relative",
      overflow: "hidden",
    }}>
      {/* Background grid */}
      <div style={{
        position: "absolute", inset: 0,
        backgroundImage: "linear-gradient(rgba(0,120,255,0.05) 1px, transparent 1px), linear-gradient(90deg, rgba(0,120,255,0.05) 1px, transparent 1px)",
        backgroundSize: "40px 40px",
      }} />

      {/* Glow orbs */}
      <div style={{ position: "absolute", top: "15%", left: "10%", width: 300, height: 300, borderRadius: "50%", background: "rgba(0,100,255,0.08)", filter: "blur(80px)" }} />
      <div style={{ position: "absolute", bottom: "20%", right: "15%", width: 200, height: 200, borderRadius: "50%", background: "rgba(0,200,150,0.06)", filter: "blur(60px)" }} />

      <Card
        style={{
          width: "100%",
          maxWidth: 420,
          background: "rgba(255,255,255,0.04)",
          border: "1px solid rgba(255,255,255,0.1)",
          borderRadius: 16,
          backdropFilter: "blur(20px)",
          boxShadow: "0 25px 50px rgba(0,0,0,0.5), 0 0 0 1px rgba(255,255,255,0.05)",
          position: "relative",
          zIndex: 1,
        }}
        styles={{ body: { padding: "40px" } }}
      >
        {/* Logo/Brand */}
        <div style={{ textAlign: "center", marginBottom: 40 }}>
          <div style={{
            display: "inline-flex", alignItems: "center", justifyContent: "center",
            width: 64, height: 64, borderRadius: 16,
            background: "linear-gradient(135deg, #0078ff, #00c6ff)",
            marginBottom: 16,
            boxShadow: "0 8px 32px rgba(0,120,255,0.4)",
          }}>
            <ThunderboltOutlined style={{ fontSize: 28, color: "#fff" }} />
          </div>
          <Title level={3} style={{ color: "#fff", margin: 0, fontFamily: "'DM Sans', sans-serif", letterSpacing: "-0.5px" }}>
            F5 Log Viewer
          </Title>
          <Text style={{ color: "rgba(255,255,255,0.45)", fontSize: 13 }}>
            Sign in to your account
          </Text>
        </div>

        <Form
          form={form}
          layout="vertical"
          onFinish={loginMutation.mutate}
          size="large"
        >
          <Form.Item name="username" rules={[{ required: true, message: "Username is required" }]}>
            <Input
              prefix={<UserOutlined style={{ color: "rgba(255,255,255,0.3)" }} />}
              placeholder="Username"
              style={{
                background: "rgba(255,255,255,0.06)",
                border: "1px solid rgba(255,255,255,0.12)",
                color: "#fff",
                borderRadius: 10,
              }}
            />
          </Form.Item>

          <Form.Item name="password" rules={[{ required: true, message: "Password is required" }]}>
            <Input.Password
              prefix={<LockOutlined style={{ color: "rgba(255,255,255,0.3)" }} />}
              placeholder="Password"
              style={{
                background: "rgba(255,255,255,0.06)",
                border: "1px solid rgba(255,255,255,0.12)",
                color: "#fff",
                borderRadius: 10,
              }}
            />
          </Form.Item>

          <Form.Item style={{ marginBottom: 0, marginTop: 8 }}>
            <Button
              type="primary"
              htmlType="submit"
              block
              loading={loginMutation.isPending}
              style={{
                height: 48,
                borderRadius: 10,
                background: "linear-gradient(135deg, #0078ff, #0056d6)",
                border: "none",
                fontSize: 15,
                fontWeight: 600,
                boxShadow: "0 4px 20px rgba(0,120,255,0.4)",
              }}
            >
              Sign In
            </Button>
          </Form.Item>
        </Form>
      </Card>
    </div>
  );
}
