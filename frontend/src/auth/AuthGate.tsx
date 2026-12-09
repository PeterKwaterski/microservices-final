import { useAuth0 } from "@auth0/auth0-react";
import type { ReactNode } from "react";
import { authConfigured } from "../config";

export function AuthGate({ children }: { children: ReactNode }) {
  const { isAuthenticated, isLoading, loginWithRedirect, error } = useAuth0();

  if (!authConfigured()) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-surface-canvas px-6">
        <div className="max-w-md text-center space-y-4 rounded-lg border border-border bg-surface-elevated p-8">
          <h1 className="text-xl font-semibold text-white">Configuration required</h1>
          <p className="text-muted text-sm">
            Set <code className="text-white/80">PUBLIC_AUTH0_*</code> in <code>frontend/.env</code>{" "}
            (see <code>.env.example</code>).
          </p>
        </div>
      </div>
    );
  }

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-surface-canvas text-muted">
        Loading…
      </div>
    );
  }

  if (error) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-surface-canvas px-6">
        <p className="text-red-400">Sign-in failed: {error.message}</p>
      </div>
    );
  }

  if (!isAuthenticated) {
    return (
      <div className="min-h-screen flex flex-col items-center justify-center bg-surface-canvas px-6 gap-8">
        <div className="text-center space-y-2">
          <h1 className="text-3xl font-semibold text-white">Assistant</h1>
          <p className="text-muted max-w-sm">Mail, Teams and GitHub in one place.</p>
        </div>
        <button type="button" className="btn-primary" onClick={() => loginWithRedirect()}>
          Sign in
        </button>
      </div>
    );
  }

  return <>{children}</>;
}
