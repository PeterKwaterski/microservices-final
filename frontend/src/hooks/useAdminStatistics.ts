import { useAuth0 } from "@auth0/auth0-react";
import { useQuery } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { useGateway } from "../api/GatewayContext";
import { AUTH0_AUDIENCE } from "../config";
import type { StatisticsWindow } from "../types/statistics";

export const ADMIN_PERMISSION = "admin:statistics";

/** Reads the Auth0 access token's permissions (RBAC) to decide whether to show admin UI.
 *  This only hides the link; the gateway enforces the permission on the API itself. */
export function useIsAdmin(): boolean {
  const { getAccessTokenSilently, isAuthenticated } = useAuth0();
  const [isAdmin, setIsAdmin] = useState(false);
  useEffect(() => {
    if (!isAuthenticated) return;
    let cancelled = false;
    getAccessTokenSilently({ authorizationParams: { audience: AUTH0_AUDIENCE } })
      .then(token => {
        const part = token?.split(".")[1];
        if (!part) return;
        const payload = JSON.parse(atob(part.replace(/-/g, "+").replace(/_/g, "/")));
        const perms: unknown = payload.permissions;
        const scopes = typeof payload.scope === "string" ? payload.scope.split(" ") : [];
        const has = (Array.isArray(perms) && perms.includes(ADMIN_PERMISSION)) || scopes.includes(ADMIN_PERMISSION);
        if (!cancelled) setIsAdmin(has);
      })
      .catch(() => undefined);
    return () => {
      cancelled = true;
    };
  }, [getAccessTokenSilently, isAuthenticated]);
  return isAdmin;
}

export function useAdminStatistics(window: StatisticsWindow) {
  const gateway = useGateway();
  return useQuery({
    queryKey: ["admin-statistics", window],
    queryFn: () => gateway.getAdminStatistics(window),
    refetchInterval: 30_000,
    retry: false,
  });
}
