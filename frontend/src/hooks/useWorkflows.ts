import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useGateway } from "../api/GatewayContext";

export function useWorkflows() {
  const gateway = useGateway();
  return useQuery({
    queryKey: ["workflows"],
    queryFn: () => gateway.listWorkflows(),
  });
}

export function useCreateWorkflow() {
  const gateway = useGateway();
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: Record<string, unknown>) => gateway.createWorkflow(body),
    onSuccess: () => void qc.invalidateQueries({ queryKey: ["workflows"] }),
  });
}

export function useUpdateWorkflow() {
  const gateway = useGateway();
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, body }: { id: string; body: Record<string, unknown> }) =>
      gateway.updateWorkflow(id, body),
    onSuccess: () => void qc.invalidateQueries({ queryKey: ["workflows"] }),
  });
}

export function useDeleteWorkflow() {
  const gateway = useGateway();
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => gateway.deleteWorkflow(id),
    onSuccess: () => void qc.invalidateQueries({ queryKey: ["workflows"] }),
  });
}

export function useRunWorkflow() {
  const gateway = useGateway();
  return useMutation({
    mutationFn: ({ id, body }: { id: string; body?: Record<string, unknown> }) =>
      gateway.runWorkflow(id, body ?? {}),
  });
}

export function useMcpCatalog() {
  const gateway = useGateway();
  return useQuery({ queryKey: ["mcp-catalog"], queryFn: () => gateway.listMcpCatalog() });
}

export function useMcpConnections() {
  const gateway = useGateway();
  return useQuery({ queryKey: ["mcp-connections"], queryFn: () => gateway.listMcpConnections() });
}

export function useCreateMcpConnection() {
  const gateway = useGateway();
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: Record<string, unknown>) => gateway.createMcpConnection(body),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ["mcp-connections"] });
      void qc.invalidateQueries({ queryKey: ["workflows"] });
    },
  });
}
