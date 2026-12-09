export type FolderEntry = {
  id: string;
  label: string;
  folderSemantic: string | null;
  hint?: string;
};

export const FOLDERS: FolderEntry[] = [
  { id: "all", label: "All mail", folderSemantic: null },
  { id: "inbox", label: "Inbox", folderSemantic: "inbox" },
  {
    id: "needs_attention",
    label: "Needs attention",
    folderSemantic: "needs_attention",
    hint: "Flagged by the assistant for you to handle",
  },
  { id: "review", label: "Review", folderSemantic: "review", hint: "Replies the assistant has drafted" },
  { id: "junk", label: "Junk", folderSemantic: "junk" },
  { id: "sent", label: "Sent", folderSemantic: "sent" },
];
