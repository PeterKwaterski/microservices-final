import { useQuery } from "@tanstack/react-query";
import { useGateway } from "../api/GatewayContext";

export function useEmails(
  folderSemantic: string | null,
  mailboxEmail: string | null,
  query: string | null,
  page: number,
) {
  const gateway = useGateway();
  return useQuery({
    queryKey: ["emails", folderSemantic, mailboxEmail, query, page],
    queryFn: () =>
      gateway.listEmails({
        page,
        page_size: 25,
        folder_semantic: folderSemantic || undefined,
        mailbox_email: mailboxEmail || undefined,
        query: query || undefined,
      }),
  });
}