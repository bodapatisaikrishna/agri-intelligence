import { motion } from "framer-motion";
import { type ReactNode, type InputHTMLAttributes, type SelectHTMLAttributes } from "react";
import { cn } from "../../lib/cn";

/* ---------------- Card ---------------- */
export function Card({ children, className, delay = 0 }: { children: ReactNode; className?: string; delay?: number }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4, delay }}
      className={cn("glass p-5 sm:p-6", className)}
    >
      {children}
    </motion.div>
  );
}

export function CardTitle({ children, right }: { children: ReactNode; right?: ReactNode }) {
  return (
    <div className="mb-4 flex items-center justify-between">
      <h2 className="font-display text-[12px] font-bold uppercase tracking-[0.12em] text-slate-500 dark:text-slate-300">
        {children}
      </h2>
      {right}
    </div>
  );
}

/* ---------------- Page header ---------------- */
export function PageHeader({ icon, title, subtitle }: { icon?: ReactNode; title: string; subtitle?: string }) {
  return (
    <div className="mb-6">
      <h1 className="flex items-center gap-2 font-display text-2xl font-extrabold tracking-tight text-slate-800 dark:text-white">
        {icon}{title}
      </h1>
      {subtitle && <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">{subtitle}</p>}
    </div>
  );
}

/* ---------------- Stat card ---------------- */
export function StatCard({ label, value, sub, accent = "brand", delay = 0 }: {
  label: string; value: ReactNode; sub?: string; accent?: "brand" | "sky" | "amber" | "rose"; delay?: number;
}) {
  const ring = {
    brand: "from-brand-400/20 to-brand-500/5 text-brand-500",
    sky: "from-sky-400/20 to-sky-500/5 text-sky-500",
    amber: "from-amber-400/20 to-amber-500/5 text-amber-500",
    rose: "from-rose-400/20 to-rose-500/5 text-rose-500",
  }[accent];
  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4, delay }} whileHover={{ y: -3 }}
      className={cn("glass relative overflow-hidden p-5")}
    >
      <div className={cn("pointer-events-none absolute -right-6 -top-6 h-20 w-20 rounded-full bg-gradient-to-br blur-xl", ring)} />
      <div className="text-xs font-medium text-slate-500 dark:text-slate-400">{label}</div>
      <div className="mt-1 font-display text-2xl font-extrabold tabular-nums text-slate-800 dark:text-white">{value}</div>
      {sub && <div className="mt-1 text-xs text-slate-500 dark:text-slate-400">{sub}</div>}
    </motion.div>
  );
}

/* ---------------- Inputs ---------------- */
export function Field({ label, ...props }: { label: string } & InputHTMLAttributes<HTMLInputElement>) {
  return (
    <label className="block">
      <span className="mb-1.5 block text-xs font-medium text-slate-500 dark:text-slate-400">{label}</span>
      <input className="field-input" {...props} />
    </label>
  );
}

export function SelectField({ label, children, ...props }: { label: string; children: ReactNode } & SelectHTMLAttributes<HTMLSelectElement>) {
  return (
    <label className="block">
      <span className="mb-1.5 block text-xs font-medium text-slate-500 dark:text-slate-400">{label}</span>
      <select className="field-input" {...props}>{children}</select>
    </label>
  );
}

export function Button({ children, ...props }: { children: ReactNode } & React.ButtonHTMLAttributes<HTMLButtonElement>) {
  return <button className="btn-primary" {...props}>{children}</button>;
}

/* ---------------- Badge ---------------- */
const BADGE: Record<string, string> = {
  low: "bg-brand-500/15 text-brand-600 dark:text-brand-300 ring-brand-500/30",
  ok: "bg-brand-500/15 text-brand-600 dark:text-brand-300 ring-brand-500/30",
  moderate: "bg-amber-500/15 text-amber-600 dark:text-amber-300 ring-amber-500/30",
  high: "bg-orange-500/15 text-orange-600 dark:text-orange-300 ring-orange-500/30",
  severe: "bg-rose-500/15 text-rose-600 dark:text-rose-300 ring-rose-500/30",
  info: "bg-sky-500/15 text-sky-600 dark:text-sky-300 ring-sky-500/30",
};
export function Badge({ tone = "low", children }: { tone?: string; children: ReactNode }) {
  return (
    <span className={cn("inline-flex items-center rounded-full px-2.5 py-0.5 text-[11px] font-bold uppercase tracking-wide ring-1", BADGE[tone] ?? BADGE.low)}>
      {children}
    </span>
  );
}

/* ---------------- Skeleton / states ---------------- */
export function Skeleton({ className }: { className?: string }) {
  return <div className={cn("animate-pulse rounded-lg bg-slate-200/70 dark:bg-white/10", className)} />;
}

export function Placeholder({ children }: { children: ReactNode }) {
  return <p className="py-2 text-sm text-slate-400 dark:text-slate-500">{children}</p>;
}

export function ErrorState({ children }: { children: ReactNode }) {
  return (
    <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-600 dark:text-rose-300">
      {children}
    </div>
  );
}

/* ---------------- Result panel (two-column module layout) ---------------- */
export function MetricBar({ label, value, max, fmt }: { label: string; value: number; max: number; fmt?: (n: number) => string }) {
  const pct = max ? Math.min(100, (Math.abs(value) / max) * 100) : 0;
  const neg = value < 0;
  return (
    <div className="my-1.5 grid grid-cols-[90px_1fr_56px] items-center gap-2 text-xs">
      <span className="text-slate-500 dark:text-slate-400">{label}</span>
      <div className="relative h-2 overflow-hidden rounded-full bg-slate-200/70 dark:bg-black/30">
        <div
          className={cn("absolute top-0 h-full rounded-full transition-all duration-500",
            neg ? "bg-gradient-to-r from-rose-500 to-rose-400" : "bg-gradient-to-r from-brand-500 to-lime-400")}
          style={neg ? { right: "50%", width: pct / 2 + "%" } : { left: 0, width: pct + "%" }}
        />
      </div>
      <span className="text-right font-semibold tabular-nums">{fmt ? fmt(value) : value}</span>
    </div>
  );
}
