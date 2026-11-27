import { createBrowserRouter } from "react-router"

import { RootRedirect } from "@/components/auth/RootRedirect"
import AdminDashboardPage from "@/features/admin/DashboardPage"
import AgentQueuePage from "@/features/agent/AgentQueuePage"
import LoginPage from "@/features/auth/LoginPage"
import RegisterPage from "@/features/auth/RegisterPage"
import ClientChatPage from "@/features/client/ClientChatPage"
import NotFoundPage from "@/features/NotFoundPage"

// Les espaces /client, /agent et /admin seront protégés par rôle à la tâche 1.6
// (<ProtectedRoute roles={[...]}> et un layout par rôle).
export const router = createBrowserRouter([
  { path: "/", element: <RootRedirect /> },
  { path: "/login", element: <LoginPage /> },
  { path: "/register", element: <RegisterPage /> },
  { path: "/client", element: <ClientChatPage /> },
  { path: "/agent", element: <AgentQueuePage /> },
  { path: "/admin", element: <AdminDashboardPage /> },
  { path: "*", element: <NotFoundPage /> },
])
