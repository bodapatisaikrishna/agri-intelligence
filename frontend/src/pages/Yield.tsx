import { useEffect, useState } from "react";
import { TrendingUp } from "lucide-react";
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid, Cell } from "recharts";
import { Card, CardTitle, PageHeader, Button, Field, SelectField, MetricBar, Placeholder, ErrorState, Skeleton } from "../components/ui";
import { api } from "../lib/api";
import { useAction } from "../lib/useAction";
import { useTheme } from "../lib/theme";

export default function Yield() {
  const { theme } = useTheme();
  const [opts, setOpts] = useState<{ countries: string[]; crops: string[] }>({ countries: [], crops: [] });
  const [form, setForm] = useState<any>({ Area: "India", Item: "Rice, paddy", Year: 2013, average_rain_fall_mm_per_year: 1100, pesticides_tonnes: 75000, avg_temp: 25 });
  const { data, loading, error, run } = useAction((b) => api.post("/predict-yield", b));

  useEffect(() => { api.get("/yield-options").then(setOpts).catch(() => {}); }, []);
  const set = (k: string, v: any) => setForm((f: any) => ({ ...f, [k]: v }));

  const maxAbs = data ? Math.max(1, ...data.explanation.top_drivers.map((d: any) => Math.abs(d.shap_value_t_ha))) : 1;
  const bars = data ? [
    { k: "Worst", v: data.worst_case_t_ha }, { k: "Expected", v: data.expected_yield_t_ha }, { k: "Best", v: data.best_case_t_ha },
  ] : [];
  const axis = theme === "dark" ? "#7c9486" : "#64748b";

  return (
    <div>
      <PageHeader icon={<TrendingUp className="h-6 w-6 text-brand-500" />} title="Yield Prediction"
        subtitle="Expected yield with a best/worst band and SHAP drivers (LightGBM, R² 0.97)." />
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-[0.9fr_1.1fr]">
        <Card>
          <CardTitle>Inputs</CardTitle>
          <div className="space-y-3">
            <SelectField label="Country" value={form.Area} onChange={(e) => set("Area", e.target.value)}>
              {opts.countries.map((c) => <option key={c}>{c}</option>)}
            </SelectField>
            <SelectField label="Crop" value={form.Item} onChange={(e) => set("Item", e.target.value)}>
              {opts.crops.map((c) => <option key={c}>{c}</option>)}
            </SelectField>
            <div className="grid grid-cols-2 gap-3">
              <Field label="Year" type="number" value={form.Year} onChange={(e) => set("Year", parseInt(e.target.value))} />
              <Field label="Avg temp (°C)" type="number" step="any" value={form.avg_temp} onChange={(e) => set("avg_temp", parseFloat(e.target.value))} />
              <Field label="Rainfall (mm/yr)" type="number" step="any" value={form.average_rain_fall_mm_per_year} onChange={(e) => set("average_rain_fall_mm_per_year", parseFloat(e.target.value))} />
              <Field label="Pesticides (t)" type="number" step="any" value={form.pesticides_tonnes} onChange={(e) => set("pesticides_tonnes", parseFloat(e.target.value))} />
            </div>
          </div>
          <div className="mt-4"><Button onClick={() => run(form)} disabled={loading}>{loading ? "Predicting…" : "Predict Yield"}</Button></div>
        </Card>

        <Card delay={0.05}>
          <CardTitle>Predicted Yield</CardTitle>
          {loading && <Skeleton className="h-56 w-full" />}
          {error && <ErrorState>{error}</ErrorState>}
          {!loading && !error && !data && <Placeholder>Fill inputs to predict yield.</Placeholder>}
          {data && (
            <div className="space-y-4">
              <div>
                <div className="font-display text-4xl font-extrabold text-brand-500">{data.expected_yield_t_ha} <span className="text-lg text-slate-400">t/ha</span></div>
                <div className="text-sm text-slate-500 dark:text-slate-400">Likely range {data.worst_case_t_ha} – {data.best_case_t_ha} t/ha (10–90%)</div>
              </div>
              <ResponsiveContainer width="100%" height={150}>
                <BarChart data={bars} margin={{ left: -20, right: 6 }}>
                  <CartesianGrid stroke={theme === "dark" ? "rgba(255,255,255,0.06)" : "rgba(0,0,0,0.06)"} vertical={false} />
                  <XAxis dataKey="k" stroke={axis} fontSize={12} tickLine={false} axisLine={false} />
                  <YAxis stroke={axis} fontSize={12} tickLine={false} axisLine={false} />
                  <Tooltip contentStyle={{ background: theme === "dark" ? "#0c120f" : "#fff", border: "1px solid rgba(120,140,130,0.25)", borderRadius: 12, fontSize: 12 }} />
                  <Bar dataKey="v" radius={[6, 6, 0, 0]}>
                    {bars.map((_, i) => <Cell key={i} fill={["#94a3b8", "#10b981", "#a3e635"][i]} />)}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
              <div>
                <div className="mb-1 text-xs font-semibold uppercase tracking-wide text-slate-400">SHAP drivers (t/ha)</div>
                {data.explanation.top_drivers.map((d: any) => (
                  <MetricBar key={d.feature} label={d.feature} value={d.shap_value_t_ha} max={maxAbs} fmt={(n) => n.toFixed(2)} />
                ))}
              </div>
              <p className="text-[11px] italic text-slate-400">{data.disclaimer}</p>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
