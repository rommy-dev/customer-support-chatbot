import { createBrowserRouter } from "react-router"

import { GuestRoute } from "@/components/auth/GuestRoute"
import { ProtectedRoute } from "@/components/auth/ProtectedRoute"
import { AdminLayout, AgentLayout, ClientLayout } from "@/components/layout/RoleLayouts"
import AdminDashboardPage from "@/features/admin/DashboardPage"
import JournalDetailPage from "@/features/admin/JournalDetailPage"
import JournalPage from "@/features/admin/JournalPage"
import AgentConversationPage from "@/features/agent/AgentConversationPage"
import AgentQueuePage from "@/features/agent/AgentQueuePage"
import LoginPage from "@/features/auth/LoginPage"
import RegisterPage from "@/features/auth/RegisterPage"
import ClientChatPage from "@/features/client/ClientChatPage"
import NotFoundPage from "@/features/NotFoundPage"
import LandingPage from "@/features/public/LandingPage"


// Chaque espace = garde de rôle (ProtectedRoute) → layout du rôle → pages.
export const router = createBrowserRouter([
  { path: "/", element: <LandingPage /> },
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
        children: [
          { path: "/agent", element: <AgentQueuePage /> },
          { path: "/agent/conversations/:conversationId", element: <AgentConversationPage /> },
        ],
      },
    ],
  },
  {
    element: <ProtectedRoute roles={["admin"]} />,
    children: [
      {
        element: <AdminLayout />,
        children: [
          { path: "/admin", element: <AdminDashboardPage /> },
          { path: "/admin/journal", element: <JournalPage /> },
          { path: "/admin/journal/:conversationId", element: <JournalDetailPage /> },
        ],
      },
    ],
  },
  { path: "*", element: <NotFoundPage /> },
])
