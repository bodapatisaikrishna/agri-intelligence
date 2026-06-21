import { useState } from "react";
import { Droplets } from "lucide-react";
import { Card, CardTitle, PageHeader, Button, Field, SelectField, StatCard, Placeholder, ErrorState, Skeleton } from "../components/ui";
import { api } from "../lib/api";
import { useAction } from "../lib/useAction";

export default function Irrigation() {
  const [form, setForm] = useState<any>({ crop: "rice", lat: 17.38, lon: 78.48, area_ha: 1, days: 7, stage: "mid", soil_type: "loamy" });
  const { data, loading, error, run } = useAction(() => api.get("/irrigation-schedule", form));
  const set = (k: string, v: any) => setForm((f: any) => ({ ...f, [k]: v }));

  return (
    <div>
      <PageHeader icon={<Droplets className="h-6 w-6 text-brand-500" />} title="Smart Irrigation"
        subtitle="FAO-56 water-balance schedule, quantities and savings vs naive watering." />
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-[0.85fr_1.15fr]">
        <Card>
          <CardTitle>Field &amp; Crop</CardTitle>
          <Field label="Crop" value={form.crop} onChange={(e) => set("crop", e.target.value)} />
          <div className="mt-3 grid grid-cols-2 gap-3">
            <Field label="Latitude" type="number" step="any" value={form.lat} onChange={(e) => set("lat", parseFloat(e.target.value))} />
            <Field label="Longitude" type="number" step="any" value={form.lon} onChange={(e) => set("lon", parseFloat(e.target.value))} />
            <Field label="Area (ha)" type="number" step="any" value={form.area_ha} onChange={(e) => set("area_ha", parseFloat(e.target.value))} />
            <Field label="Days" type="number" min={1} max={14} value={form.days} onChange={(e) => set("days", parseInt(e.target.value))} />
            <SelectField label="Stage" value={form.stage} onChange={(e) => set("stage", e.target.value)}>
              <option>initial</option><option>mid</option><option>late</option>
            </SelectField>
            <SelectField label="Soil" value={form.soil_type} onChange={(e) => set("soil_type", e.target.value)}>
              <option>sandy</option><option>loamy</option><option>clay</option>
            </SelectField>
          </div>
          <div className="mt-4"><Button onClick={() => run()} disabled={loading}>{loading ? "Computing…" : "Build Schedule"}</Button></div>
        </Card>

        <div className="space-y-5">
          {loading && <Card><Skeleton className="h-40 w-full" /></Card>}
          {error && <Card><ErrorState>{error}</ErrorState></Card>}
          {!loading && !error && !data && <Card><Placeholder>Enter field details for a schedule.</Placeholder></Card>}
          {data && (
            <>
              <div className="grid grid-cols-3 gap-4">
                <StatCard label="Water needed" value={`${data.total_irrigation_mm} mm`} sub={`${data.total_irrigation_liters.toLocaleString()} L`} accent="sky" />
                <StatCard label="Events" value={data.irrigation_events} sub={`${data.forecast_days} days`} accent="brand" />
                <StatCard label="Saved vs naive" value={`${data.water_saved_vs_naive_pct}%`} accent="brand" />
              </div>
              <Card delay={0.05}>
                <CardTitle>Daily Plan</CardTitle>
                <div className="space-y-1">
                  {data.daily_plan.map((e: any, i: number) => (
                    <div key={i} className="grid grid-cols-[64px_1fr_auto] items-center gap-2 border-b border-slate-200/40 py-1.5 text-xs last:border-0 dark:border-white/5">
                      <span className="text-slate-500 dark:text-slate-400">{e.date.slice(5)}</span>
                      <span className="text-slate-600 dark:text-slate-300">ETc {e.etc_mm} · depletion {e.depletion_mm} mm</span>
                      <span className={`font-semibold ${e.irrigate ? "text-sky-500" : "text-slate-400"}`}>{e.irrigate ? `💧 ${e.irrigation_mm} mm` : "—"}</span>
                    </div>
                  ))}
                </div>
                <p className="mt-3 text-[11px] italic text-slate-400">{data.explanation.method}</p>
              </Card>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
