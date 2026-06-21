import { useState } from "react";
import { Outlet } from "react-router-dom";
import { useTheme } from "../../lib/theme";
import { Sidebar } from "./Sidebar";
import { Topbar } from "./Topbar";

export function Layout() {
  const [open, setOpen] = useState(false);
  const { theme } = useTheme();
  return (
    <>
      <div className={`app-bg ${theme}`} />
      <div className="mx-auto flex max-w-[1400px] gap-6 px-4 py-5 sm:px-6">
        <Sidebar open={open} onClose={() => setOpen(false)} />
        <main className="min-w-0 flex-1">
          <Topbar onMenu={() => setOpen(true)} />
          <Outlet />
        </main>
      </div>
    </>
  );
}
