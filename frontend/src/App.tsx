import { Auth0Provider } from "@auth0/auth0-react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Route, Routes } from "react-router-dom";
import { AppLayout } from "./components/AppLayout";
import { GatewayProvider } from "./api/GatewayContext";
import { AuthGate } from "./auth/AuthGate";
import { AUTH0_AUDIENCE, AUTH0_CLIENT_ID, AUTH0_DOMAIN, authConfigured } from "./config";
import { AccountsPage } from "./pages/AccountsPage";
import { AdminPage } from "./pages/AdminPage";
import { BriefingPage } from "./pages/BriefingPage";
import { HomePage } from "./pages/HomePage";
import { MailPage } from "./pages/MailPage";
import { MemoryPage } from "./pages/MemoryPage";
import { TeamsPage } from "./pages/TeamsPage";
import { WorkflowsPage } from "./pages/WorkflowsPage";
import "./index.css";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: { retry: 1, staleTime: 30_000 },
  },
});

function AuthenticatedApp() {
  return (
    <GatewayProvider>
      <Routes>
        <Route element={<AppLayout />}>
          <Route path="/" element={<HomePage />} />
          <Route path="/briefing" element={<BriefingPage />} />
          <Route path="/mail" element={<MailPage />} />
          <Route path="/teams" element={<TeamsPage />} />
          <Route path="/workflows" element={<WorkflowsPage />} />
          <Route path="/memory" element={<MemoryPage />} />
          <Route path="/settings/accounts" element={<AccountsPage />} />
          <Route path="/admin" element={<AdminPage />} />
        </Route>
      </Routes>
    </GatewayProvider>
  );
}

export function App() {
  const inner = (
    <BrowserRouter>
      <AuthGate>
        <AuthenticatedApp />
      </AuthGate>
    </BrowserRouter>
  );

  if (!authConfigured()) {
    return (
      <QueryClientProvider client={queryClient}>
        <BrowserRouter>
          <AuthGate>{null}</AuthGate>
        </BrowserRouter>
      </QueryClientProvider>
    );
  }

  return (
    <QueryClientProvider client={queryClient}>
      <Auth0Provider
        domain={AUTH0_DOMAIN}
        clientId={AUTH0_CLIENT_ID}
        authorizationParams={{
          redirect_uri: typeof window !== "undefined" ? window.location.origin : undefined,
          audience: AUTH0_AUDIENCE,
        }}
        cacheLocation="localstorage"
      >
        {inner}
      </Auth0Provider>
    </QueryClientProvider>
  );
}

export default App;
