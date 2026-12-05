import { useCallback, useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { GatewayError } from "../../api/gatewayClient";
import { useEmails } from "../../hooks/useEmails";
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
    <div className="h-screen flex flex-col overflow-hidden">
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
          error={listError}
        />
        <ReadingPane emailId={selectedId} reviewContext={folderId === "review"} />
      </div>
    </div>
  );
}