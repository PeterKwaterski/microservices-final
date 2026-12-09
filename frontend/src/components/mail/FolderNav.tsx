import { Link } from "react-router-dom";
import { useAccounts } from "../../hooks/useAccounts";
import { FOLDERS } from "./folders";

type FolderNavProps = {
  activeFolderId: string;
  onSelectFolder: (folderId: string) => void;
};

export function FolderNav({ activeFolderId, onSelectFolder }: FolderNavProps) {
  const accounts = useAccounts();
  const noAccounts = accounts.data != null && accounts.data.items.length === 0;
  return (
    <nav className="flex flex-col h-full border-r border-border bg-[#1a1a1a] w-60 shrink-0">
      {noAccounts && (
        <div className="p-3 border-b border-border">
          <Link to="/settings/accounts" className="btn-primary w-full text-center text-sm block">
            Connect an account
          </Link>
        </div>
      )}
      <ul className="flex-1 overflow-y-auto py-2 text-sm">
        {FOLDERS.map(folder => {
          const active = folder.id === activeFolderId;
          return (
            <li key={folder.id}>
              <button
                type="button"
                title={folder.hint}
                onClick={() => onSelectFolder(folder.id)}
                className={`w-full text-left px-4 py-2 border-l-2 transition-colors ${
                  active
                    ? "border-white bg-surface-row-hover text-white font-medium"
                    : "border-transparent text-white/75 hover:bg-surface-row-hover hover:text-white"
                }`}
              >
                {folder.label}
              </button>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
