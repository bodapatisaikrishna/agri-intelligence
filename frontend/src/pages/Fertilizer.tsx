import { useEffect, useState } from "react";
import { FlaskConical, Leaf } from "lucide-react";
import { Card, CardTitle, PageHeader, Button, Field, SelectField, Placeholder, ErrorState, Skeleton } from "../components/ui";
import { api } from "../lib/api";
import { useAction } from "../lib/useAction";

export default function Fertilizer() {
  const [crops, setCrops] = useState<string[]>([]);
  const [form, setForm] = useState<any>({ crop: "rice", area_ha: 2, soil_n: 30, soil_p2o5: 15, soil_k2o: 20 });
  const { data, loading, error, run } = useAction((b) => api.post("/recommend-fertilizer", b));
  useEffect(() => { api.get("/fertilizer-crops").then((d) => setCrops(d.crops)).catch(() => {}); }, []);
  const set = (k: string, v: any) => setForm((f: any) => ({ ...f, [k]: v }));
  const def = data?.nutrient_deficit_kg_ha;

  return (
    <div>
      <PageHeader icon={<FlaskConical className="h-6 w-6 text-brand-500" />} title="Fertilizer Recommendation"
        subtitle="Deficit-based NPK plan with dosage, timing, cost and an organic alternative." />
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-[0.9fr_1.1fr]">
        <Card>
          <CardTitle>Soil Test &amp; Crop</CardTitle>
          <div className="space-y-3">
            <SelectField label="Crop" value={form.crop} onChange={(e) => set("crop", e.target.value)}>
              {crops.map((c) => <option key={c}>{c}</option>)}
            </SelectField>
            <Field label="Field size (ha)" type="number" step="any" value={form.area_ha} onChange={(e) => set("area_ha", parseFloat(e.target.value))} />
            <div className="grid grid-cols-3 gap-3">
              <Field label="Soil N" type="number" step="any" value={form.soil_n} onChange={(e) => set("soil_n", parseFloat(e.target.value))} />
              <Field label="Soil P₂O₅" type="number" step="any" value={form.soil_p2o5} onChange={(e) => set("soil_p2o5", parseFloat(e.target.value))} />
              <Field label="Soil K₂O" type="number" step="any" value={form.soil_k2o} onChange={(e) => set("soil_k2o", parseFloat(e.target.value))} />
            </div>
          </div>
          <div className="mt-4"><Button onClick={() => run(form)} disabled={loading}>{loading ? "Calculating…" : "Recommend Fertilizer"}</Button></div>
        </Card>

        <Card delay={0.05}>
          <CardTitle>Fertilizer Plan</CardTitle>
          {loading && <Skeleton className="h-48 w-full" />}
          {error && <ErrorState>{error}</ErrorState>}
          {!loading && !error && !data && <Placeholder>Enter soil-test values for a plan.</Placeholder>}
          {data && (
            <div className="space-y-3">
              <div className="rounded-2xl border border-slate-200/60 bg-white/40 p-4 dark:border-white/10 dark:bg-white/[0.03]">
                <div className="text-xs text-slate-500 dark:text-slate-400">Nutrient deficit (kg/ha)</div>
                <div className="mt-1 text-sm font-semibold text-slate-800 dark:text-white">N {def.N} · P₂O₅ {def.P2O5} · K₂O {def.K2O}</div>
                <div className="mt-3 space-y-2">
                  {data.fertilizer_plan.length ? data.fertilizer_plan.map((p: any) => (
                    <div key={p.product} className="flex items-center justify-between text-sm">
                      <span className="font-semibold text-slate-800 dark:text-white">{p.product}</span>
                      <span className="text-slate-500 dark:text-slate-400">{p.dose_kg_per_ha} kg/ha · {p.total_kg} kg</span>
                      <span className="font-semibold tabular-nums">₹{p.est_cost}</span>
                    </div>
                  )) : <div className="text-sm font-medium text-brand-500">Soil already meets requirements — no fertilizer needed.</div>}
                </div>
                {data.total_est_cost ? <div className="mt-3 border-t border-slate-200/50 pt-2 text-right font-bold dark:border-white/10">Total: ₹{data.total_est_cost}</div> : null}
              </div>
              <div className="rounded-2xl border border-slate-200/60 bg-white/40 p-4 text-sm dark:border-white/10 dark:bg-white/[0.03]">
                <div className="mb-1 text-xs font-semibold uppercase tracking-wide text-slate-400">Application timing</div>
                <ul className="ml-4 list-disc space-y-0.5 text-slate-600 dark:text-slate-300">
                  {data.application_timing.map((t: string, i: number) => <li key={i}>{t}</li>)}
                </ul>
                <div className="mt-3 flex items-start gap-2 text-brand-500"><Leaf className="mt-0.5 h-4 w-4 shrink-0" /><span className="text-slate-600 dark:text-slate-300">{data.organic_alternative}</span></div>
              </div>
              <p className="text-[11px] italic text-slate-400">{data.disclaimer}</p>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
