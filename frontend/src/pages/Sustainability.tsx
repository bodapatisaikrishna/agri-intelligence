import { useState } from "react";
import { Leaf } from "lucide-react";
import { Card, CardTitle, PageHeader, Button, Field, MetricBar, Placeholder, ErrorState, Skeleton, Badge } from "../components/ui";
import { api } from "../lib/api";
import { useAction } from "../lib/useAction";

const PRACTICES: [string, string][] = [
  ["reduced_tillage", "Reduced tillage"], ["cover_cropping", "Cover crops"],
  ["efficient_irrigation", "Efficient irrigation"], ["agroforestry", "Agroforestry"],
];

export default function Sustainability() {
  const [form, setForm] = useState<any>({ area_ha: 2, yield_t_ha: 4, nitrogen_kg: 200, phosphate_kg: 100, potash_kg: 100, diesel_litre: 120, electricity_kwh: 800, irrigation_m3: 9000 });
  const [practices, setPractices] = useState<string[]>(["reduced_tillage"]);
  const { data, loading, error, run } = useAction(() => api.post("/sustainability", { ...form, practices }));
  const set = (k: string, v: number) => setForm((f: any) => ({ ...f, [k]: v }));
  const toggle = (p: string) => setPractices((cur) => cur.includes(p) ? cur.filter((x) => x !== p) : [...cur, p]);

  const idx = data?.sustainability_index ?? 0;
  const idxTone = idx >= 55 ? "ok" : idx >= 35 ? "moderate" : "severe";
  const maxE = data ? Math.max(1, ...data.emission_breakdown.map((b: any) => b.emissions_kg_co2e)) : 1;

  return (
    <div>
      <PageHeader icon={<Leaf className="h-6 w-6 text-brand-500" />} title="Sustainability Score"
        subtitle="Carbon & water footprint, a 0–100 index, and carbon-credit potential." />
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-[0.9fr_1.1fr]">
        <Card>
          <CardTitle>Farm Inputs (per season)</CardTitle>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Area (ha)" type="number" step="any" value={form.area_ha} onChange={(e) => set("area_ha", parseFloat(e.target.value))} />
            <Field label="Yield (t/ha)" type="number" step="any" value={form.yield_t_ha} onChange={(e) => set("yield_t_ha", parseFloat(e.target.value))} />
            <Field label="Nitrogen (kg)" type="number" step="any" value={form.nitrogen_kg} onChange={(e) => set("nitrogen_kg", parseFloat(e.target.value))} />
            <Field label="P₂O₅ (kg)" type="number" step="any" value={form.phosphate_kg} onChange={(e) => set("phosphate_kg", parseFloat(e.target.value))} />
            <Field label="Diesel (L)" type="number" step="any" value={form.diesel_litre} onChange={(e) => set("diesel_litre", parseFloat(e.target.value))} />
            <Field label="Irrigation (m³)" type="number" step="any" value={form.irrigation_m3} onChange={(e) => set("irrigation_m3", parseFloat(e.target.value))} />
          </div>
          <div className="mt-4">
            <div className="mb-2 text-xs font-medium text-slate-500 dark:text-slate-400">Regenerative practices</div>
            <div className="flex flex-wrap gap-2">
              {PRACTICES.map(([k, label]) => (
                <button key={k} onClick={() => toggle(k)}
                  className={`rounded-lg px-3 py-1.5 text-xs font-semibold ring-1 transition ${practices.includes(k)
                    ? "bg-brand-500/20 text-brand-600 ring-brand-500/40 dark:text-brand-300"
                    : "bg-black/5 text-slate-500 ring-transparent dark:bg-white/5 dark:text-slate-400"}`}>
                  {label}
                </button>
              ))}
            </div>
          </div>
          <div className="mt-4"><Button onClick={() => run()} disabled={loading}>{loading ? "Calculating…" : "Assess Sustainability"}</Button></div>
        </Card>

        <Card delay={0.05}>
          <CardTitle right={data ? <Badge tone={idxTone}>{data.rating}</Badge> : undefined}>Footprint &amp; Score</CardTitle>
          {loading && <Skeleton className="h-56 w-full" />}
          {error && <ErrorState>{error}</ErrorState>}
          {!loading && !error && !data && <Placeholder>Enter farm inputs to assess.</Placeholder>}
          {data && (
            <div className="space-y-3">
              <div>
                <div className="font-display text-4xl font-extrabold text-brand-500">{idx}<span className="text-lg text-slate-400">/100</span></div>
                <div className="text-sm text-slate-500 dark:text-slate-400">{data.total_emissions_kg_co2e} kg CO₂e · {data.carbon_intensity_kg_co2e_per_tonne} kg/t{data.water_footprint_m3_per_tonne ? ` · ${data.water_footprint_m3_per_tonne} m³/t` : ""}</div>
              </div>
              <div>
                <div className="mb-1 text-xs font-semibold uppercase tracking-wide text-slate-400">Emission sources (kg CO₂e)</div>
                {data.emission_breakdown.map((b: any) => (
                  <MetricBar key={b.source} label={b.source.replace("_kg", "").replace("_", " ")} value={b.emissions_kg_co2e} max={maxE} fmt={(n) => String(Math.round(n))} />
                ))}
              </div>
              {data.carbon_credit.potential_tco2e_per_year > 0 && (
                <div className="rounded-xl border border-brand-500/30 bg-brand-500/10 p-3 text-sm">
                  <span className="font-semibold text-brand-600 dark:text-brand-300">Carbon credit: {data.carbon_credit.potential_tco2e_per_year} tCO₂e/yr ≈ ${data.carbon_credit.indicative_value_usd_per_year}/yr</span>
                </div>
              )}
              <div className="rounded-xl border border-slate-200/60 bg-white/40 p-3 text-sm text-slate-600 dark:border-white/10 dark:bg-white/[0.03] dark:text-slate-300">
                {data.recommendations.map((r: any, i: number) => <div key={i}>🌿 {r.description}</div>)}
              </div>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
