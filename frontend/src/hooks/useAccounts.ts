import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useGateway } from "../api/GatewayContext";
import type { ProviderName } from "../types/accounts";

export function useAccounts() {
  const gateway = useGateway();
  return useQuery({
    queryKey: ["accounts"],
    queryFn: () => gateway.listAccounts(),
  });
}

export function useDisconnectAccount() {
  const gateway = useGateway();
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (mailbox: string) => gateway.disconnectAccount(mailbox),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["accounts"] }),
  });
}

export function useConnectProvider() {
  const gateway = useGateway();
  return useMutation({
    mutationFn: (provider: ProviderName) => gateway.startProviderAuthorize(provider),
  });
}