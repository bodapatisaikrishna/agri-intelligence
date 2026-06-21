import { useEffect, useState } from "react";
import { Satellite, Thermometer, Droplet, Wind, Sprout } from "lucide-react";
import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, Tooltip, CartesianGrid } from "recharts";
import { Card, CardTitle, PageHeader, Button, Field, SelectField, Placeholder, ErrorState, Skeleton, Badge } from "../components/ui";
import { api } from "../lib/api";
import { useAction } from "../lib/useAction";
import { useTheme } from "../lib/theme";

const SENSORS = [
  { icon: Thermometer, label: "Soil temp", value: "24.6 °C", tone: "amber" },
  { icon: Droplet, label: "Soil moisture", value: "38 %", tone: "sky" },
  { icon: Wind, label: "Wind", value: "12 km/h", tone: "brand" },
  { icon: Sprout, label: "Canopy NDVI", value: "0.71", tone: "brand" },
];

export default function DigitalTwin() {
  const { theme } = useTheme();
  const [crops, setCrops] = useState<string[]>([]);
  const [form, setForm] = useState<any>({ crop: "maize", lat: 17.38, lon: 78.48, sowing_date: "2023-06-15", season_days: 130, fertilizer_n_kg_ha: 120, irrigation_strategy: "full" });
  const sim = useAction(() => api.post("/twin/simulate", form));
  const cmp = useAction(() => api.post("/twin/compare", { crop: form.crop, lat: form.lat, lon: form.lon, sowing_date: form.sowing_date, season_days: form.season_days }));
  useEffect(() => { api.get("/twin/crops").then((d) => setCrops(d.crops)).catch(() => {}); }, []);
  const set = (k: string, v: any) => setForm((f: any) => ({ ...f, [k]: v }));

  const d = sim.data;
  const series = d ? d.trajectory.map((t: any, i: number) => ({ day: i, biomass: t.biomass_t_ha, stress: +(t.water_stress * 100).toFixed(0) })) : [];
  const axis = theme === "dark" ? "#7c9486" : "#64748b";

  return (
    <div>
      <PageHeader icon={<Satellite className="h-6 w-6 text-brand-500" />} title="Digital Twin"
        subtitle="Simulate a real past season from historical weather; compare management strategies." />

      {/* Field map + sensors */}
      <div className="mb-5 grid grid-cols-1 gap-5 lg:grid-cols-[1.4fr_1fr]">
        <Card>
          <CardTitle right={<Badge tone="ok">live</Badge>}>Farm Map</CardTitle>
          <div className="relative grid h-52 place-items-center overflow-hidden rounded-2xl bg-gradient-to-br from-brand-500/20 via-sky-500/10 to-emerald-700/20">
            <div className="absolute inset-0 opacity-30" style={{ backgroundImage: "linear-gradient(rgba(255,255,255,0.15) 1px,transparent 1px),linear-gradient(90deg,rgba(255,255,255,0.15) 1px,transparent 1px)", backgroundSize: "32px 32px" }} />
            <div className="z-10 text-center">
              <Satellite className="mx-auto h-8 w-8 text-brand-500" />
              <div className="mt-1 text-sm font-semibold text-slate-700 dark:text-white">Field A · 2.0 ha</div>
              <div className="text-xs text-slate-500 dark:text-slate-400">Satellite imagery placeholder</div>
            </div>
          </div>
        </Card>
        <div className="grid grid-cols-2 gap-4">
          {SENSORS.map((s) => (
            <Card key={s.label} className="!p-4">
              <div className="flex items-center gap-2 text-xs text-slate-500 dark:text-slate-400"><s.icon className="h-4 w-4 text-brand-500" />{s.label}</div>
              <div className="mt-1 font-display text-xl font-bold text-slate-800 dark:text-white">{s.value}</div>
            </Card>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-[0.85fr_1.15fr]">
        <Card>
          <CardTitle>Scenario Setup</CardTitle>
          <SelectField label="Crop" value={form.crop} onChange={(e) => set("crop", e.target.value)}>
            {crops.map((c) => <option key={c}>{c}</option>)}
          </SelectField>
          <div className="mt-3 grid grid-cols-2 gap-3">
            <Field label="Latitude" type="number" step="any" value={form.lat} onChange={(e) => set("lat", parseFloat(e.target.value))} />
            <Field label="Longitude" type="number" step="any" value={form.lon} onChange={(e) => set("lon", parseFloat(e.target.value))} />
            <Field label="Sowing date" type="date" value={form.sowing_date} onChange={(e) => set("sowing_date", e.target.value)} />
            <Field label="Season days" type="number" value={form.season_days} onChange={(e) => set("season_days", parseInt(e.target.value))} />
            <Field label="Fertilizer N (kg/ha)" type="number" step="any" value={form.fertilizer_n_kg_ha} onChange={(e) => set("fertilizer_n_kg_ha", parseFloat(e.target.value))} />
            <SelectField label="Irrigation" value={form.irrigation_strategy} onChange={(e) => set("irrigation_strategy", e.target.value)}>
              <option value="rainfed">Rainfed</option><option value="deficit">Deficit</option><option value="full">Full</option>
            </SelectField>
          </div>
          <div className="mt-4 space-y-2">
            <Button onClick={() => sim.run()} disabled={sim.loading}>{sim.loading ? "Simulating…" : "Run Simulation"}</Button>
            <button onClick={() => cmp.run()} disabled={cmp.loading}
              className="w-full rounded-xl bg-black/5 py-2.5 text-sm font-semibold text-brand-600 ring-1 ring-brand-500/20 hover:bg-brand-500/10 dark:bg-white/5 dark:text-brand-300">
              {cmp.loading ? "Comparing…" : "Compare Strategies"}
            </button>
          </div>
        </Card>

        <Card delay={0.05}>
          <CardTitle>Twin Output</CardTitle>
          {(sim.loading || cmp.loading) && <Skeleton className="h-56 w-full" />}
          {(sim.error || cmp.error) && <ErrorState>{sim.error || cmp.error}</ErrorState>}
          {!sim.loading && !cmp.loading && !sim.error && !cmp.error && !d && !cmp.data && <Placeholder>Run a scenario to see crop growth &amp; yield.</Placeholder>}

          {d && !cmp.loading && (
            <div className="space-y-3">
              <div className="flex items-baseline justify-between">
                <div>
                  <div className="text-xs text-slate-500 dark:text-slate-400">Predicted yield</div>
                  <div className="font-display text-3xl font-extrabold text-brand-500">{d.predicted_yield_t_ha} t/ha</div>
                </div>
                <Badge tone={d.maturity_reached ? "ok" : "moderate"}>{d.maturity_reached ? "matured" : "cut short"}</Badge>
              </div>
              <div className="text-xs text-slate-500 dark:text-slate-400">Biomass {d.final_biomass_t_ha} t/ha · {d.season_days_simulated} days · {d.total_irrigation_mm} mm · {d.water_stress_days} stress days</div>
              <ResponsiveContainer width="100%" height={180}>
                <LineChart data={series} margin={{ left: -20, right: 6, top: 6 }}>
                  <CartesianGrid stroke={theme === "dark" ? "rgba(255,255,255,0.06)" : "rgba(0,0,0,0.06)"} vertical={false} />
                  <XAxis dataKey="day" stroke={axis} fontSize={11} tickLine={false} axisLine={false} />
                  <YAxis stroke={axis} fontSize={11} tickLine={false} axisLine={false} />
                  <Tooltip contentStyle={{ background: theme === "dark" ? "#0c120f" : "#fff", border: "1px solid rgba(120,140,130,0.25)", borderRadius: 12, fontSize: 12 }} />
                  <Line type="monotone" dataKey="biomass" stroke="#10b981" strokeWidth={2.5} dot={false} name="Biomass t/ha" />
                  <Line type="monotone" dataKey="stress" stroke="#f87171" strokeWidth={1.5} strokeDasharray="4 3" dot={false} name="Water stress %" />
                </LineChart>
              </ResponsiveContainer>
              <p className="text-[11px] italic text-slate-400">{d.method}</p>
            </div>
          )}

          {cmp.data && (
            <div className="space-y-2">
              <div className="text-sm font-semibold text-slate-800 dark:text-white">Strategy comparison (same weather)</div>
              {cmp.data.scenarios.map((s: any) => {
                const maxY = Math.max(...cmp.data.scenarios.map((x: any) => x.predicted_yield_t_ha)) || 1;
                return (
                  <div key={s.label} className="grid grid-cols-[140px_1fr_46px] items-center gap-2 text-xs">
                    <span className="text-slate-500 dark:text-slate-400">{s.label}</span>
                    <div className="h-2.5 overflow-hidden rounded-full bg-slate-200/70 dark:bg-black/30">
                      <div className="h-full rounded-full bg-gradient-to-r from-brand-500 to-lime-400" style={{ width: (s.predicted_yield_t_ha / maxY) * 100 + "%" }} />
                    </div>
                    <span className="text-right font-semibold tabular-nums">{s.predicted_yield_t_ha}</span>
                  </div>
                );
              })}
              <div className="text-sm text-slate-500 dark:text-slate-400">Best: <span className="font-semibold text-brand-500">{cmp.data.best}</span></div>
              <p className="text-[11px] italic text-slate-400">{cmp.data.note}</p>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
