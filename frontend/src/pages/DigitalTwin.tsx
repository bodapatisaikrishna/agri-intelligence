import { useEffect, useState } from "react";
import { Satellite } from "lucide-react";
import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, Tooltip, CartesianGrid } from "recharts";
import { Card, CardTitle, PageHeader, Button, Field, SelectField, Placeholder, ErrorState, Skeleton, Badge } from "../components/ui";
import { api } from "../lib/api";
import { useAction } from "../lib/useAction";
import { useLang } from "../lib/i18n";
import { useFarm } from "../lib/farm";
import { ACRES_PER_HA, quintalsPerAcre } from "../lib/units";
import { useTheme } from "../lib/theme";

const CROP_ID: Record<string, string> = { rice: "paddy", soybeans: "soybean" };

export default function DigitalTwin() {
  const { t } = useLang();
  const { farm, crops: known } = useFarm();
  const { theme } = useTheme();
  const [crops, setCrops] = useState<string[]>([]);
  const [form, setForm] = useState<any>({ crop: "rice", sowing_date: `${new Date().getFullYear() - 1}-06-15`, season_days: 130, n_per_acre: 48, irrigation_strategy: "full" });
  const sim = useAction(() => {
    const { n_per_acre, ...rest } = form;
    return api.post("/twin/simulate", { ...rest, lat: farm.lat, lon: farm.lon, fertilizer_n_kg_ha: n_per_acre * ACRES_PER_HA });
  });
  const cmp = useAction(() => api.post("/twin/compare", { crop: form.crop, lat: farm.lat, lon: farm.lon, sowing_date: form.sowing_date, season_days: form.season_days }));
  useEffect(() => { api.get("/twin/crops").then((d) => setCrops(d.crops.filter((c: string) => c !== "default"))).catch(() => {}); }, []);
  const set = (k: string, v: any) => setForm((f: any) => ({ ...f, [k]: v }));

  const d = sim.data;
  const series = d ? d.trajectory.map((p: any, i: number) => ({ day: i, biomass: +quintalsPerAcre(p.biomass_t_ha).toFixed(1), stress: +(p.water_stress * 100).toFixed(0) })) : [];
  const axis = theme === "dark" ? "#7c9486" : "#64748b";

  return (
    <div>
      <PageHeader icon={<Satellite className="h-6 w-6 text-brand-500" />} title={t("Season simulator")}
        subtitle={t("See how a crop would have grown near {d} in a past season, using that year's real weather.", { d: farm.district })} />

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-[0.85fr_1.15fr]">
        <Card>
          <CardTitle>{t("Season")}</CardTitle>
          <SelectField label={t("Crop")} value={form.crop} onChange={(e) => set("crop", e.target.value)}>
            {crops.map((c) => <option key={c} value={c}>{t(known.find((k) => k.id === (CROP_ID[c] ?? c))?.name ?? c)}</option>)}
          </SelectField>
          <div className="mt-3 grid grid-cols-2 gap-3">
            <Field label={t("Sowing date")} type="date" value={form.sowing_date} onChange={(e) => set("sowing_date", e.target.value)} />
            <Field label={t("Crop days")} type="number" value={form.season_days} onChange={(e) => set("season_days", parseInt(e.target.value))} />
            <Field label={t("Nitrogen (kg per acre)")} type="number" step="any" value={form.n_per_acre} onChange={(e) => set("n_per_acre", parseFloat(e.target.value))} />
            <SelectField label={t("Watering")} value={form.irrigation_strategy} onChange={(e) => set("irrigation_strategy", e.target.value)}>
              <option value="rainfed">{t("Rain only")}</option><option value="deficit">{t("Some watering")}</option><option value="full">{t("Full watering")}</option>
            </SelectField>
          </div>
          <div className="mt-4 space-y-2">
            <Button onClick={() => sim.run()} disabled={sim.loading}>{sim.loading ? t("Please wait…") : t("Run")}</Button>
            <button onClick={() => cmp.run()} disabled={cmp.loading}
              className="w-full rounded-xl bg-black/5 py-2.5 text-sm font-semibold text-brand-600 ring-1 ring-brand-500/20 hover:bg-brand-500/10 dark:bg-white/5 dark:text-brand-300">
              {cmp.loading ? t("Please wait…") : t("Compare ways of farming")}
            </button>
          </div>
        </Card>

        <Card delay={0.05}>
          <CardTitle>{t("Result")}</CardTitle>
          {(sim.loading || cmp.loading) && <Skeleton className="h-56 w-full" />}
          {(sim.error || cmp.error) && <ErrorState>{sim.error || cmp.error}</ErrorState>}
          {!sim.loading && !cmp.loading && !sim.error && !cmp.error && !d && !cmp.data && <Placeholder>{t("Press Run to see the result.")}</Placeholder>}

          {d && !cmp.loading && (
            <div className="space-y-3">
              <div className="flex items-baseline justify-between">
                <div>
                  <div className="text-xs text-slate-500 dark:text-slate-400">{t("Yield in this simulation")}</div>
                  <div className="font-display text-3xl font-extrabold text-brand-500">{t("{n} quintals per acre", { n: quintalsPerAcre(d.predicted_yield_t_ha).toFixed(1) })}</div>
                </div>
                <Badge tone={d.maturity_reached ? "ok" : "moderate"}>{d.maturity_reached ? t("Ripened") : t("Not ripe")}</Badge>
              </div>
              <div className="text-xs text-slate-500 dark:text-slate-400">{t("{a} days · {b} mm water given · {c} dry days", { a: d.season_days_simulated, b: d.total_irrigation_mm, c: d.water_stress_days })}</div>
              <ResponsiveContainer width="100%" height={180}>
                <LineChart data={series} margin={{ left: -20, right: 6, top: 6 }}>
                  <CartesianGrid stroke={theme === "dark" ? "rgba(255,255,255,0.06)" : "rgba(0,0,0,0.06)"} vertical={false} />
                  <XAxis dataKey="day" stroke={axis} fontSize={11} tickLine={false} axisLine={false} />
                  <YAxis stroke={axis} fontSize={11} tickLine={false} axisLine={false} />
                  <Tooltip contentStyle={{ background: theme === "dark" ? "#0c120f" : "#fff", border: "1px solid rgba(120,140,130,0.25)", borderRadius: 12, fontSize: 12 }} />
                  <Line type="monotone" dataKey="biomass" stroke="#10b981" strokeWidth={2.5} dot={false} name={t("Plant weight (quintals per acre)")} />
                  <Line type="monotone" dataKey="stress" stroke="#f87171" strokeWidth={1.5} strokeDasharray="4 3" dot={false} name={t("Water shortage %")} />
                </LineChart>
              </ResponsiveContainer>
              <p className="text-sm text-slate-500 dark:text-slate-400">{t("This is a simple computer model, not a promise. Real yields also depend on pests, disease and variety.")}</p>
            </div>
          )}

          {cmp.data && (
            <div className="space-y-2">
              <div className="text-sm font-semibold text-slate-800 dark:text-white">{t("Yield in quintals per acre, same weather")}</div>
              {cmp.data.scenarios.map((s: any) => {
                const maxY = Math.max(...cmp.data.scenarios.map((x: any) => x.predicted_yield_t_ha)) || 1;
                return (
                  <div key={s.label} className="grid grid-cols-[140px_1fr_46px] items-center gap-2 text-xs">
                    <span className="text-slate-500 dark:text-slate-400">{t(s.label)}</span>
                    <div className="h-2.5 overflow-hidden rounded-full bg-slate-200/70 dark:bg-black/30">
                      <div className="h-full rounded-full bg-gradient-to-r from-brand-500 to-lime-400" style={{ width: (s.predicted_yield_t_ha / maxY) * 100 + "%" }} />
                    </div>
                    <span className="text-right font-semibold tabular-nums">{quintalsPerAcre(s.predicted_yield_t_ha).toFixed(1)}</span>
                  </div>
                );
              })}
              <div className="text-sm text-slate-500 dark:text-slate-400">{t("Best")}: <span className="font-semibold text-brand-500">{t(cmp.data.best)}</span></div>
              <p className="text-sm text-slate-500 dark:text-slate-400">{t("This is a simple computer model, not a promise. Real yields also depend on pests, disease and variety.")}</p>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
