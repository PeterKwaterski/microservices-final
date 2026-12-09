import { useCallback, useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { GatewayError } from "../../api/gatewayClient";
import { useDeleteEmail, useEmails, useEmptyJunk } from "../../hooks/useEmails";
import { FOLDERS } from "./folders";
import { FolderNav } from "./FolderNav";
import { MessageList } from "./MessageList";
import { ReadingPane } from "./ReadingPane";
import { TopBar } from "./TopBar";

export function MailShell() {
  const [searchParams, setSearchParams] = useSearchParams();
  const folderId = searchParams.get("folder") ?? "all";
  const mailbox = searchParams.get("mailbox") ?? "";
  const query = searchParams.get("q") ?? "";
  const selectedId = searchParams.get("id");
  const page = Math.max(1, Number(searchParams.get("page") ?? "1") || 1);

  const [searchInput, setSearchInput] = useState(query);

  useEffect(() => {
    setSearchInput(query);
  }, [query]);

  useEffect(() => {
    const t = setTimeout(() => {
      setSearchParams(
        prev => {
          const next = new URLSearchParams(prev);
          if (searchInput) next.set("q", searchInput);
          else next.delete("q");
          next.set("page", "1");
          return next;
        },
        { replace: true },
      );
    }, 350);
    return () => clearTimeout(t);
  }, [searchInput, setSearchParams]);

  const folderSemantic = useMemo(() => {
    return FOLDERS.find(f => f.id === folderId)?.folderSemantic ?? null;
  }, [folderId]);

  const emails = useEmails(folderSemantic, mailbox || null, query || null, page);
  const deleteEmail = useDeleteEmail();
  const emptyJunk = useEmptyJunk();
  const [notice, setNotice] = useState<string | null>(null);

  const listError =
    emails.error instanceof GatewayError
      ? emails.error.message
      : emails.error
        ? "Could not load mail"
        : null;

  const setFolder = useCallback(
    (id: string) => {
      setSearchParams(prev => {
        const next = new URLSearchParams(prev);
        next.set("folder", id);
        next.set("page", "1");
        next.delete("id");
        return next;
      });
    },
    [setSearchParams],
  );

  const selectMessage = useCallback(
    (id: string) => {
      setSearchParams(prev => {
        const next = new URLSearchParams(prev);
        next.set("id", id);
        return next;
      });
    },
    [setSearchParams],
  );

  const deleteSelected = useCallback(async () => {
    if (!selectedId || deleteEmail.isPending) return;
    const items = emails.data?.items ?? [];
    const index = items.findIndex(i => i.email_id === selectedId);
    const next = items[index + 1] ?? items[index - 1] ?? null;
    setNotice(null);
    try {
      await deleteEmail.mutateAsync(selectedId);
      setSearchParams(prev => {
        const params = new URLSearchParams(prev);
        if (next) params.set("id", next.email_id);
        else params.delete("id");
        return params;
      });
    } catch (e) {
      setNotice(e instanceof Error ? e.message : "Couldn't delete this message.");
    }
  }, [selectedId, deleteEmail, emails.data, setSearchParams]);

  // Delete key deletes the open message, as in Outlook (but not while typing).
  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if (e.key !== "Delete") return;
      const target = e.target as HTMLElement | null;
      if (target && (target.isContentEditable || ["INPUT", "TEXTAREA", "SELECT"].includes(target.tagName))) return;
      void deleteSelected();
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [deleteSelected]);

  async function handleEmptyJunk() {
    const total = emails.data?.total ?? 0;
    if (!confirm(`Move ${total} message${total === 1 ? "" : "s"} in Junk to Trash?`)) return;
    setNotice(null);
    try {
      const result = await emptyJunk.mutateAsync(mailbox || null);
      setNotice(result.failed ? `${result.deleted} moved to Trash, ${result.failed} couldn't be moved.` : null);
      setSearchParams(prev => {
        const params = new URLSearchParams(prev);
        params.delete("id");
        return params;
      });
    } catch (e) {
      setNotice(e instanceof Error ? e.message : "Couldn't empty Junk.");
    }
  }

  const setPage = useCallback(
    (p: number) => {
      setSearchParams(prev => {
        const next = new URLSearchParams(prev);
        next.set("page", String(p));
        return next;
      });
    },
    [setSearchParams],
  );

  return (
    <div className="flex flex-1 min-h-0 flex-col overflow-hidden">
      <TopBar
        search={searchInput}
        onSearchChange={setSearchInput}
        mailbox={mailbox}
        onMailboxChange={value => {
          setSearchParams(prev => {
            const next = new URLSearchParams(prev);
            if (value) next.set("mailbox", value);
            else next.delete("mailbox");
            next.set("page", "1");
            return next;
          });
        }}
      />
      <div className="flex flex-1 min-h-0">
        <FolderNav
          activeFolderId={folderId}
          onSelectFolder={id => setFolder(id)}
        />
        <MessageList
          items={emails.data?.items ?? []}
          selectedId={selectedId}
          onSelect={selectMessage}
          total={emails.data?.total ?? 0}
          page={page}
          pageSize={emails.data?.page_size ?? 25}
          onPageChange={setPage}
          isLoading={emails.isLoading}
          error={notice ?? listError}
          folderCategory={{ needs_attention: "needs_attention", review: "draft_ready", junk: "junk" }[folderId] ?? null}
          onEmptyFolder={folderId === "junk" ? () => void handleEmptyJunk() : undefined}
          emptyingFolder={emptyJunk.isPending}
        />
        <ReadingPane
          emailId={selectedId}
          reviewContext={folderId === "review"}
          onDelete={() => void deleteSelected()}
          deleting={deleteEmail.isPending}
        />
      </div>
    </div>
  );
}
