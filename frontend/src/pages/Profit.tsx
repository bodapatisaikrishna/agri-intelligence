import { useState } from "react";
import { Wallet } from "lucide-react";
import { Card, CardTitle, PageHeader, Button, Field, Placeholder, ErrorState, Skeleton } from "../components/ui";
import { api } from "../lib/api";
import { useAction } from "../lib/useAction";

export default function Profit() {
  const [form, setForm] = useState<any>({ area_ha: 2, price_per_ton: 22000, expected_yield_t_ha: 3.16 });
  const { data, loading, error, run } = useAction((b) => api.post("/analyze-profit", b));
  const set = (k: string, v: number) => setForm((f: any) => ({ ...f, [k]: v }));
  const pos = data && data.net_profit >= 0;

  return (
    <div>
      <PageHeader icon={<Wallet className="h-6 w-6 text-brand-500" />} title="Profit Analysis"
        subtitle="Revenue, ROI, break-even and an itemized cost breakdown." />
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-[0.9fr_1.1fr]">
        <Card>
          <CardTitle>Economics</CardTitle>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Field size (ha)" type="number" step="any" value={form.area_ha} onChange={(e) => set("area_ha", parseFloat(e.target.value))} />
            <Field label="Price (₹/ton)" type="number" step="any" value={form.price_per_ton} onChange={(e) => set("price_per_ton", parseFloat(e.target.value))} />
          </div>
          <div className="mt-3"><Field label="Expected yield (t/ha)" type="number" step="any" value={form.expected_yield_t_ha} onChange={(e) => set("expected_yield_t_ha", parseFloat(e.target.value))} /></div>
          <p className="mt-2 text-xs text-slate-400">Costs use indicative per-ha defaults.</p>
          <div className="mt-4"><Button onClick={() => run(form)} disabled={loading}>{loading ? "Analyzing…" : "Analyze Profit"}</Button></div>
        </Card>

        <Card delay={0.05}>
          <CardTitle>Profitability</CardTitle>
          {loading && <Skeleton className="h-48 w-full" />}
          {error && <ErrorState>{error}</ErrorState>}
          {!loading && !error && !data && <Placeholder>Fill inputs to analyze.</Placeholder>}
          {data && (
            <div className="space-y-3">
              <div className="rounded-2xl border border-slate-200/60 bg-white/40 p-4 dark:border-white/10 dark:bg-white/[0.03]">
                <div className="text-xs text-slate-500 dark:text-slate-400">Net profit</div>
                <div className={`font-display text-4xl font-extrabold ${pos ? "text-brand-500" : "text-rose-500"}`}>₹{data.net_profit.toLocaleString()}</div>
                <div className="text-sm text-slate-500 dark:text-slate-400">ROI {data.roi_percent}% · margin {data.profit_margin_percent}%</div>
              </div>
              <div className="rounded-2xl border border-slate-200/60 bg-white/40 p-4 text-sm dark:border-white/10 dark:bg-white/[0.03]">
                <Row label="Revenue" value={`₹${data.revenue.toLocaleString()}`} bold />
                <Row label="Total cost" value={`₹${data.total_cost.toLocaleString()}`} bold />
                {data.cost_breakdown.map((c: any) => (
                  <Row key={c.item} label={`· ${c.item}`} value={`₹${c.total_cost.toLocaleString()}`} muted />
                ))}
                <div className="my-2 border-t border-slate-200/50 dark:border-white/10" />
                <Row label="Break-even yield" value={`${data.break_even_yield_t_ha} t/ha`} />
                <Row label="Break-even price" value={`₹${data.break_even_price_per_ton}/t`} />
              </div>
              <p className="text-[11px] italic text-slate-400">{data.disclaimer}</p>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}

function Row({ label, value, bold, muted }: { label: string; value: string; bold?: boolean; muted?: boolean }) {
  return (
    <div className={`flex items-center justify-between py-1 ${muted ? "text-slate-500 dark:text-slate-400" : "text-slate-700 dark:text-slate-200"}`}>
      <span className={`capitalize ${bold ? "font-semibold" : ""}`}>{label}</span>
      <span className={`tabular-nums ${bold ? "font-semibold" : ""}`}>{value}</span>
    </div>
  );
}
