import { useAuth0 } from "@auth0/auth0-react";
import { createContext, useContext, useMemo, type ReactNode } from "react";
import { AUTH0_AUDIENCE } from "../config";
import { createGatewayClient, type GatewayClient } from "./gatewayClient";

const GatewayContext = createContext<GatewayClient | null>(null);

export function GatewayProvider({ children }: { children: ReactNode }) {
  const { getAccessTokenSilently, isAuthenticated } = useAuth0();

  const client = useMemo(
    () =>
      createGatewayClient(async () => {
        if (!isAuthenticated) throw new Error("Not signed in");
        const token = await getAccessTokenSilently({
          authorizationParams: { audience: AUTH0_AUDIENCE },
        });
        if (!token) throw new Error("No access token");
        return token;
      }),
    [getAccessTokenSilently, isAuthenticated],
  );

  return <GatewayContext.Provider value={client}>{children}</GatewayContext.Provider>;
}

export function useGateway(): GatewayClient {
  const client = useContext(GatewayContext);
  if (!client) throw new Error("useGateway must be used within GatewayProvider");
  return client;
}
