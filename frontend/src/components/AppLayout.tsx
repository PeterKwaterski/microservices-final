import { Outlet } from "react-router-dom";
import { AppHeader } from "./AppHeader";

export function AppLayout() {
  return (
    <div className="min-h-screen bg-surface-canvas text-white flex flex-col">
      <AppHeader />
      <div className="flex flex-1 min-h-0 flex-col">
        <Outlet />
      </div>
    </div>
  );
}
