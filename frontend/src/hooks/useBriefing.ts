import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useGateway } from "../api/GatewayContext";
import { useWorkflows, useRunWorkflow } from "./useWorkflows";

export function useBriefing() {
  const gateway = useGateway();
  return useQuery({
    queryKey: ["briefing"],
    queryFn: () => gateway.getLatestBriefing(),
    staleTime: 60_000,
  });
}

export function useRefreshBriefing() {
  const { data: workflows } = useWorkflows();
  const run = useRunWorkflow();
  const qc = useQueryClient();

  return useMutation({
    mutationFn: async () => {
      const daily = workflows?.items.find(w => w.system_key === "daily_briefing");
      if (!daily) throw new Error("Daily briefing workflow not found");
      await run.mutateAsync({ id: daily.id });
      await qc.invalidateQueries({ queryKey: ["briefing"] });
    },
  });
}
