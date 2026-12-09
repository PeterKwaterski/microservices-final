import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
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

/** Move a message to the provider's Trash / Deleted Items. */
export function useDeleteEmail() {
  const gateway = useGateway();
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (emailId: string) => gateway.deleteEmail(emailId),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["emails"] }),
  });
}

/** Move everything in Junk to the provider's Trash. */
export function useEmptyJunk() {
  const gateway = useGateway();
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (mailboxEmail: string | null) => gateway.emptyJunk(mailboxEmail),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["emails"] }),
  });
}
