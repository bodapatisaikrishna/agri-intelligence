import { useEffect, useState } from "react";
import { BarChart3 } from "lucide-react";
import { ResponsiveContainer, AreaChart, Area, XAxis, YAxis, Tooltip, CartesianGrid } from "recharts";
import { Card, CardTitle, PageHeader, Button, Field, SelectField, Placeholder, ErrorState, Skeleton, Badge } from "../components/ui";
import { api } from "../lib/api";
import { useAction } from "../lib/useAction";
import { useTheme } from "../lib/theme";

export default function Market() {
  const { theme } = useTheme();
  const [coms, setComs] = useState<string[]>([]);
  const [commodity, setCommodity] = useState("Wheat");
  const [months, setMonths] = useState(6);
  const [store, setStore] = useState(1);
  const { data, loading, error, run } = useAction(() =>
    api.get("/forecast-price", { commodity, months, storage_cost_pct_per_month: store }));
  useEffect(() => { api.get("/market-commodities").then((d) => setComs(d.commodities)).catch(() => {}); }, []);

  const series = data ? [{ month: data.as_of, price: data.current_price, low: data.current_price, high: data.current_price },
    ...data.forecast.map((p: any) => ({ month: p.month, price: p.price, low: p.low, high: p.high }))] : [];
  const axis = theme === "dark" ? "#7c9486" : "#64748b";

  return (
    <div>
      <PageHeader icon={<BarChart3 className="h-6 w-6 text-brand-500" />} title="Market Intelligence"
        subtitle="Price forecast, best-selling month and a store-vs-sell signal (World Bank data + LSTM)." />
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-[0.8fr_1.2fr]">
        <Card>
          <CardTitle>Commodity &amp; Horizon</CardTitle>
          <SelectField label="Commodity" value={commodity} onChange={(e) => setCommodity(e.target.value)}>
            {coms.map((c) => <option key={c}>{c}</option>)}
          </SelectField>
          <div className="mt-3 grid grid-cols-2 gap-3">
            <Field label="Months ahead" type="number" min={1} max={12} value={months} onChange={(e) => setMonths(parseInt(e.target.value))} />
            <Field label="Storage %/mo" type="number" step="any" value={store} onChange={(e) => setStore(parseFloat(e.target.value))} />
          </div>
          <div className="mt-4"><Button onClick={() => run()} disabled={loading}>{loading ? "Forecasting…" : "Forecast Price"}</Button></div>
          <p className="mt-2 text-xs text-slate-400">1-mo accuracy ≈ random-walk; value is timing.</p>
        </Card>

        <Card delay={0.05}>
          <CardTitle right={data ? <Badge tone={data.decision.action === "store" ? "high" : "ok"}>{data.decision.action.replace("_", " ")}</Badge> : undefined}>Forecast &amp; Decision</CardTitle>
          {loading && <Skeleton className="h-56 w-full" />}
          {error && <ErrorState>{error}</ErrorState>}
          {!loading && !error && !data && <Placeholder>Pick a commodity to forecast.</Placeholder>}
          {data && (
            <div className="space-y-3">
              <div className="flex items-baseline justify-between">
                <div>
                  <div className="text-xs text-slate-500 dark:text-slate-400">Current ({data.as_of})</div>
                  <div className="font-display text-3xl font-extrabold text-slate-800 dark:text-white">${data.current_price}</div>
                </div>
                <div className="text-right text-sm text-slate-500 dark:text-slate-400">
                  Best ${data.best_selling_price}<br />in {data.best_selling_month}
                </div>
              </div>
              <ResponsiveContainer width="100%" height={190}>
                <AreaChart data={series} margin={{ left: -8, right: 6, top: 6 }}>
                  <defs>
                    <linearGradient id="mkt" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor="#10b981" stopOpacity={0.35} /><stop offset="100%" stopColor="#10b981" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid stroke={theme === "dark" ? "rgba(255,255,255,0.06)" : "rgba(0,0,0,0.06)"} vertical={false} />
                  <XAxis dataKey="month" stroke={axis} fontSize={11} tickLine={false} axisLine={false} />
                  <YAxis stroke={axis} fontSize={11} tickLine={false} axisLine={false} domain={["auto", "auto"]} />
                  <Tooltip contentStyle={{ background: theme === "dark" ? "#0c120f" : "#fff", border: "1px solid rgba(120,140,130,0.25)", borderRadius: 12, fontSize: 12 }} />
                  <Area type="monotone" dataKey="high" stroke="none" fill="url(#mkt)" />
                  <Area type="monotone" dataKey="price" stroke="#10b981" strokeWidth={2.5} fillOpacity={0} />
                </AreaChart>
              </ResponsiveContainer>
              <div className="rounded-xl border border-slate-200/60 bg-white/40 p-3 text-sm text-slate-600 dark:border-white/10 dark:bg-white/[0.03] dark:text-slate-300">{data.decision.rationale}</div>
              <p className="text-[11px] italic text-slate-400">{data.explanation.note}</p>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
