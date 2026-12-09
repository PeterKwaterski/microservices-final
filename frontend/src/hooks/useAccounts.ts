import {
  useMutation,
  useQuery,
  useQueryClient,
  type UseQueryOptions,
} from "@tanstack/react-query";
import { useGateway } from "../api/GatewayContext";
import type { ConnectionListResponse } from "../types/accounts";
import type { ProviderName } from "../types/accounts";

type AccountsQueryOptions = Omit<
  UseQueryOptions<ConnectionListResponse>,
  "queryKey" | "queryFn"
>;

export function useAccounts(options: AccountsQueryOptions = {}) {
  const gateway = useGateway();
  return useQuery({
    queryKey: ["accounts"],
    queryFn: () => gateway.listAccounts(),
    ...options,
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

export type ConnectProviderInput = {
  provider: ProviderName;
  backfillMaxMessages: number;
};

export function useConnectProvider() {
  const gateway = useGateway();
  return useMutation({
    mutationFn: ({ provider, backfillMaxMessages }: ConnectProviderInput) =>
      gateway.startProviderAuthorize(provider, backfillMaxMessages),
  });
}
