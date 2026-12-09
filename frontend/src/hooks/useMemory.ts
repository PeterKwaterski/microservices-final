import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useGateway } from "../api/GatewayContext";

export function useMemoryFacts(page = 1) {
  const gateway = useGateway();
  return useQuery({
    queryKey: ["memory", page],
    queryFn: () => gateway.listMemoryFacts(page),
  });
}

export function useDeactivateFact() {
  const gateway = useGateway();
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => gateway.deactivateMemoryFact(id),
    onSuccess: () => void qc.invalidateQueries({ queryKey: ["memory"] }),
  });
}

export function useMemoryCommand() {
  const gateway = useGateway();
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (instruction: string) => gateway.memoryCommand(instruction),
    onSuccess: () => void qc.invalidateQueries({ queryKey: ["memory"] }),
  });
}
