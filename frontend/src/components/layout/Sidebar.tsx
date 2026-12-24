import { NavLink } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import { Leaf, X } from "lucide-react";
import { NAV } from "../../nav";
import { cn } from "../../lib/cn";
import { useLang } from "../../lib/i18n";

function NavList({ onNavigate }: { onNavigate?: () => void }) {
  const { t } = useLang();
  return (
    <nav className="flex flex-col gap-1">
      {NAV.map((item) => (
        <NavLink
          key={item.path}
          to={item.path}
          end={item.path === "/"}
          onClick={onNavigate}
          className={({ isActive }) =>
            cn(
              "group flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition",
              isActive
                ? "bg-gradient-to-r from-brand-500/90 to-brand-400/90 text-emerald-950 shadow-glow"
                : "text-slate-500 hover:bg-black/5 hover:text-slate-800 dark:text-slate-400 dark:hover:bg-white/5 dark:hover:text-white",
            )
          }
        >
          <item.icon className="h-[18px] w-[18px] shrink-0" />
          <span className="truncate">{t(item.label)}</span>
        </NavLink>
      ))}
    </nav>
  );
}

function Brand() {
  const { t } = useLang();
  return (
    <div className="mb-6 flex items-center gap-3 px-1">
      <div className="grid h-11 w-11 place-items-center rounded-2xl bg-gradient-to-br from-brand-400 to-brand-500 shadow-glow">
        <Leaf className="h-6 w-6 text-emerald-950" />
      </div>
      <div className="leading-tight">
        <div className="font-display text-lg font-extrabold text-slate-800 dark:text-white">
          Agri<span className="text-brand-500">Intel</span>
        </div>
        <div className="text-[11px] text-slate-400">{t("For Indian farmers")}</div>
      </div>
    </div>
  );
}

export function Sidebar({ open, onClose }: { open: boolean; onClose: () => void }) {
  return (
    <>
      {/* Desktop */}
      <aside className="hidden w-[260px] shrink-0 lg:block">
        <div className="glass sticky top-5 h-[calc(100vh-40px)] overflow-y-auto p-4">
          <Brand />
          <NavList />
        </div>
      </aside>

      {/* Mobile drawer */}
      <AnimatePresence>
        {open && (
          <>
            <motion.div
              initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
              onClick={onClose}
              className="fixed inset-0 z-40 bg-black/50 backdrop-blur-sm lg:hidden"
            />
            <motion.aside
              initial={{ x: -300 }} animate={{ x: 0 }} exit={{ x: -300 }}
              transition={{ type: "spring", stiffness: 300, damping: 30 }}
              className="fixed inset-y-0 left-0 z-50 w-[260px] overflow-y-auto border-r border-white/10 bg-white p-4 dark:bg-[#0a0f0d] lg:hidden"
            >
              <button onClick={onClose} className="absolute right-3 top-3 text-slate-400 hover:text-slate-700 dark:hover:text-white">
                <X className="h-5 w-5" />
              </button>
              <Brand />
              <NavList onNavigate={onClose} />
            </motion.aside>
          </>
        )}
      </AnimatePresence>
    </>
  );
}
