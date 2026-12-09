import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { GatewayError } from "../api/gatewayClient";
import { useGateway } from "../api/GatewayContext";
import type { DraftSendOverrides } from "../types/email";

export function useCreateDraft() {
  const gateway = useGateway();
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (threadId: string) => gateway.createDraft(threadId),
    onSuccess: async (result, threadId) => {
      await qc.invalidateQueries({ queryKey: ["draft-by-thread", threadId] });
      await qc.prefetchQuery({
        queryKey: ["draft", result.draft_id],
        queryFn: () => gateway.getDraft(result.draft_id),
      });
    },
  });
}

export function useDraftByThread(threadId: string | null) {
  const gateway = useGateway();
  return useQuery({
    queryKey: ["draft-by-thread", threadId],
    queryFn: () => gateway.getDraftByThread(threadId!),
    enabled: Boolean(threadId),
    retry: (failureCount, error) => {
      if (error instanceof GatewayError && error.status === 404) return false;
      return failureCount < 2;
    },
  });
}

export function useDraft(draftId: string | null) {
  const gateway = useGateway();
  return useQuery({
    queryKey: ["draft", draftId],
    queryFn: () => gateway.getDraft(draftId!),
    enabled: Boolean(draftId),
    refetchInterval: query => {
      const status = query.state.data?.send_status;
      if (status === "queued") return 2000;
      return false;
    },
  });
}

export function useSendDraft() {
  const gateway = useGateway();
  return useMutation({
    mutationFn: ({ draftId, overrides }: { draftId: string; overrides?: DraftSendOverrides }) =>
      gateway.sendDraft(draftId, overrides),
  });
}

export function useDraftSendStatus(draftId: string | null, poll: boolean) {
  const gateway = useGateway();
  return useQuery({
    queryKey: ["draft-send-status", draftId],
    queryFn: () => gateway.getDraftSendStatus(draftId!),
    enabled: Boolean(draftId) && poll,
    refetchInterval: query => {
      const status = query.state.data?.send_status;
      if (status === "queued") return 1500;
      return false;
    },
  });
}
