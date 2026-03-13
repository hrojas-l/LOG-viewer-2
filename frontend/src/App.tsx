import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { QueryClientProvider as QCProvider } from "@tanstack/react-query";
import { ConfigProvider, theme } from "antd";
import { Toaster } from "react-hot-toast";
import LoginPage from "@/components/auth/LoginPage";
import DashboardPage from "@/components/dashboard/DashboardPage";
import ProtectedRoute from "@/components/auth/ProtectedRoute";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      staleTime: 30_000,
      refetchOnWindowFocus: false,
    },
  },
});

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <ConfigProvider
        theme={{
          algorithm: theme.darkAlgorithm,
          token: {
            colorPrimary: "#0078ff",
            colorBgBase: "#060d1f",
            colorBgContainer: "rgba(255,255,255,0.03)",
            colorBorder: "rgba(255,255,255,0.1)",
            borderRadius: 8,
            fontFamily: "'DM Sans', 'Inter', -apple-system, sans-serif",
          },
          components: {
            Table: {
              colorBgContainer: "transparent",
              headerBg: "rgba(255,255,255,0.04)",
              rowHoverBg: "rgba(255,255,255,0.04)",
              borderColor: "rgba(255,255,255,0.06)",
            },
            Select: {
              colorBgContainer: "rgba(255,255,255,0.06)",
            },
            Input: {
              colorBgContainer: "rgba(255,255,255,0.06)",
            },
            Card: {
              colorBgContainer: "rgba(255,255,255,0.03)",
            },
            Menu: {
              itemBg: "transparent",
              itemSelectedBg: "rgba(0,120,255,0.15)",
              itemSelectedColor: "#0078ff",
              itemColor: "rgba(255,255,255,0.65)",
            },
          },
        }}
      >
        <Toaster
          position="top-right"
          toastOptions={{
            style: {
              background: "#1a2540",
              color: "#fff",
              border: "1px solid rgba(255,255,255,0.1)",
            },
          }}
        />
        <BrowserRouter>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route
              path="/dashboard"
              element={
                <ProtectedRoute>
                  <DashboardPage />
                </ProtectedRoute>
              }
            />
            <Route path="/" element={<Navigate to="/dashboard" replace />} />
            <Route path="*" element={<Navigate to="/dashboard" replace />} />
          </Routes>
        </BrowserRouter>
      </ConfigProvider>
    </QueryClientProvider>
  );
}
