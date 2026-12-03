import { createBrowserRouter } from "react-router"

import { GuestRoute } from "@/components/auth/GuestRoute"
import { ProtectedRoute } from "@/components/auth/ProtectedRoute"
import { AdminLayout, AgentLayout, ClientLayout } from "@/components/layout/RoleLayouts"
import { AgentNavDrawer } from "@/features/agent/AgentNav"
import { ClientNavDrawer } from "@/features/client/ClientNav"
import JournalDetailPage from "@/features/admin/JournalDetailPage"
import JournalPage from "@/features/admin/JournalPage"
import UsersPage from "@/features/admin/UsersPage"
import AgentConversationPage from "@/features/agent/AgentConversationPage"
import AgentQueuePage from "@/features/agent/AgentQueuePage"
import LoginPage from "@/features/auth/LoginPage"
import RegisterPage from "@/features/auth/RegisterPage"
import ClientChatPage from "@/features/client/ClientChatPage"
import PastConversationPage from "@/features/client/PastConversationPage"
import NotFoundPage from "@/features/NotFoundPage"
import ProfilePage from "@/features/profile/ProfilePage"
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
        children: [
          { path: "/client", element: <ClientChatPage /> },
          { path: "/client/conversations/:conversationId", element: <PastConversationPage /> },
          { path: "/client/profile", element: <ProfilePage mobileMenu={<ClientNavDrawer />} /> },
        ],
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
          { path: "/agent/profile", element: <ProfilePage mobileMenu={<AgentNavDrawer />} /> },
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
          {
            path: "/admin",
            // Chargé à la demande : la bibliothèque de graphiques ne pèse pas sur les clients.
            lazy: async () => ({ Component: (await import("@/features/admin/DashboardPage")).default }),
            HydrateFallback: () => null,
          },
          { path: "/admin/journal", element: <JournalPage /> },
          { path: "/admin/journal/:conversationId", element: <JournalDetailPage /> },
          { path: "/admin/users", element: <UsersPage /> },
          { path: "/admin/profile", element: <ProfilePage /> },
        ],
      },
    ],
  },
  { path: "*", element: <NotFoundPage /> },
])
