import { Search, Bell, Sun, Moon, Menu, CloudSun } from "lucide-react";
import { useTheme } from "../../lib/theme";

export function Topbar({ onMenu }: { onMenu: () => void }) {
  const { theme, toggle } = useTheme();
  return (
    <header className="glass mb-6 flex items-center gap-3 px-4 py-3">
      <button onClick={onMenu} className="rounded-lg p-2 text-slate-500 hover:bg-black/5 dark:hover:bg-white/5 lg:hidden">
        <Menu className="h-5 w-5" />
      </button>

      <div className="relative hidden flex-1 sm:block">
        <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
        <input
          placeholder="Search modules, crops, schemes…"
          className="w-full max-w-md rounded-xl border border-slate-300 bg-white/60 py-2 pl-9 pr-3 text-sm outline-none focus:border-brand-500 focus:ring-4 focus:ring-brand-500/15 dark:border-white/10 dark:bg-black/20"
        />
      </div>
      <div className="flex-1 sm:hidden" />

      <div className="hidden items-center gap-2 rounded-xl bg-brand-500/10 px-3 py-2 text-xs font-semibold text-brand-600 ring-1 ring-brand-500/20 dark:text-brand-300 md:flex">
        <CloudSun className="h-4 w-4" /> 31°C · Clear · Hyderabad
      </div>

      <button onClick={toggle} aria-label="Toggle theme"
        className="rounded-xl p-2 text-slate-500 ring-1 ring-transparent transition hover:bg-black/5 hover:text-slate-800 dark:text-slate-400 dark:hover:bg-white/5 dark:hover:text-white">
        {theme === "dark" ? <Sun className="h-5 w-5" /> : <Moon className="h-5 w-5" />}
      </button>

      <button className="relative rounded-xl p-2 text-slate-500 hover:bg-black/5 hover:text-slate-800 dark:text-slate-400 dark:hover:bg-white/5 dark:hover:text-white">
        <Bell className="h-5 w-5" />
        <span className="absolute right-1.5 top-1.5 h-2 w-2 rounded-full bg-rose-500" />
      </button>

      <div className="flex items-center gap-2 rounded-xl py-1 pl-1 pr-2">
        <div className="grid h-9 w-9 place-items-center rounded-full bg-gradient-to-br from-sky-400 to-brand-500 text-sm font-bold text-white">BK</div>
        <div className="hidden text-left leading-tight sm:block">
          <div className="text-xs font-semibold text-slate-800 dark:text-white">bkrish1</div>
          <div className="text-[11px] text-slate-400">Farm owner</div>
        </div>
      </div>
    </header>
  );
}
