import { useAuth0 } from "@auth0/auth0-react";
import { Link, useLocation } from "react-router-dom";
import { useIsAdmin } from "../hooks/useAdminStatistics";

const links = [
  { to: "/briefing", label: "Briefing" },
  { to: "/mail", label: "Mail" },
  { to: "/teams", label: "Teams" },
  { to: "/workflows", label: "Workflows" },
  { to: "/memory", label: "Memory" },
  { to: "/settings/accounts", label: "Accounts" },
];

export function AppHeader() {
  const { user, logout } = useAuth0();
  const location = useLocation();
  const isAdmin = useIsAdmin();
  const navLinks = isAdmin ? [...links, { to: "/admin", label: "Admin" }] : links;

  return (
    <header className="flex items-center gap-4 h-12 px-4 border-b border-border bg-surface-canvas shrink-0">
      <Link to="/briefing" className="text-sm font-semibold tracking-wide text-white hover:text-white/90">
        Assistant
      </Link>
      <nav className="flex items-center gap-3">
        {navLinks.map(link => (
          <Link
            key={link.to}
            to={link.to}
            className={`text-xs transition-colors ${
              location.pathname.startsWith(link.to) ? "text-white" : "text-muted hover:text-white"
            }`}
          >
            {link.label}
          </Link>
        ))}
      </nav>
      <div className="flex-1" />
      <span className="text-xs text-muted truncate max-w-[140px]" title={user?.email}>
        {user?.email}
      </span>
      <button
        type="button"
        className="btn-ghost text-xs py-1 px-2"
        onClick={() => logout({ logoutParams: { returnTo: window.location.origin } })}
      >
        Sign out
      </button>
    </header>
  );
}
