import { createBrowserRouter } from "react-router"

import { GuestRoute } from "@/components/auth/GuestRoute"
import { ProtectedRoute } from "@/components/auth/ProtectedRoute"
import { RootRedirect } from "@/components/auth/RootRedirect"
import { AdminLayout, AgentLayout, ClientLayout } from "@/components/layout/RoleLayouts"
import AdminDashboardPage from "@/features/admin/DashboardPage"
import AgentQueuePage from "@/features/agent/AgentQueuePage"
import LoginPage from "@/features/auth/LoginPage"
import RegisterPage from "@/features/auth/RegisterPage"
import ClientChatPage from "@/features/client/ClientChatPage"
import NotFoundPage from "@/features/NotFoundPage"

// Chaque espace = garde de rôle (ProtectedRoute) → layout du rôle → pages.
export const router = createBrowserRouter([
  { path: "/", element: <RootRedirect /> },
  {
    element: <GuestRoute />,
    children: [
      { path: "/login", element: <LoginPage /> },
      { path: "/register", element: <RegisterPage /> },
    ],
  },
  {
    element: <ProtectedRoute roles={["client"]} />,
    children: [
      {
        element: <ClientLayout />,
        children: [{ path: "/client", element: <ClientChatPage /> }],
      },
    ],
  },
  {
    element: <ProtectedRoute roles={["agent"]} />,
    children: [
      {
        element: <AgentLayout />,
        children: [{ path: "/agent", element: <AgentQueuePage /> }],
      },
    ],
  },
  {
    element: <ProtectedRoute roles={["admin"]} />,
    children: [
      {
        element: <AdminLayout />,
        children: [{ path: "/admin", element: <AdminDashboardPage /> }],
      },
    ],
  },
  { path: "*", element: <NotFoundPage /> },
])
