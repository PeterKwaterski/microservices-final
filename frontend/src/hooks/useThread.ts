import { useQuery } from "@tanstack/react-query";
import { useGateway } from "../api/GatewayContext";

export function useThread(emailId: string | null) {
  const gateway = useGateway();
  return useQuery({
    queryKey: ["thread", emailId],
    queryFn: () => gateway.getThread(emailId!),
    enabled: Boolean(emailId),
  });
}
