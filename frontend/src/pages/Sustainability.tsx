import { useState } from "react";
import { Leaf } from "lucide-react";
import { Card, CardTitle, PageHeader, Button, Field, MetricBar, Placeholder, ErrorState, Skeleton, Badge } from "../components/ui";
import { api } from "../lib/api";
import { useAction } from "../lib/useAction";
import { useLang } from "../lib/i18n";
import { useFarm } from "../lib/farm";
import { toHa, tonnesPerHa } from "../lib/units";

const PRACTICES: [string, string][] = [
  ["reduced_tillage", "Reduced tillage"], ["cover_cropping", "Cover crops"],
  ["efficient_irrigation", "Efficient irrigation"], ["agroforestry", "Agroforestry"],
];

const SOURCE: Record<string, string> = {
  nitrogen_kg: "Nitrogen", phosphate_kg: "Phosphorus", potash_kg: "Potash", diesel_litre: "Diesel", electricity_kwh: "Electricity",
};

export default function Sustainability() {
  const { t } = useLang();
  const { farm } = useFarm();
  const [form, setForm] = useState<any>({ acres: farm.acres, yield_q: 16, nitrogen_kg: 200, phosphate_kg: 100, potash_kg: 100, diesel_litre: 120, electricity_kwh: 800, irrigation_m3: 9000 });
  const [practices, setPractices] = useState<string[]>(["reduced_tillage"]);
  const { data, loading, error, run } = useAction(() => {
    const { acres, yield_q, ...inputs } = form;
    return api.post("/sustainability", { ...inputs, area_ha: toHa(acres), yield_t_ha: tonnesPerHa(yield_q), practices });
  });
  const set = (k: string, v: number) => setForm((f: any) => ({ ...f, [k]: v }));
  const toggle = (p: string) => setPractices((cur) => cur.includes(p) ? cur.filter((x) => x !== p) : [...cur, p]);

  const idx = data?.sustainability_index ?? 0;
  const idxTone = idx >= 55 ? "ok" : idx >= 35 ? "moderate" : "severe";
  const maxE = data ? Math.max(1, ...data.emission_breakdown.map((b: any) => b.emissions_kg_co2e)) : 1;

  return (
    <div>
      <PageHeader icon={<Leaf className="h-6 w-6 text-brand-500" />} title={t("Sustainability")}
        subtitle={t("How gentle your farming is on soil, water and air, out of 100.")} />
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-[0.9fr_1.1fr]">
        <Card>
          <CardTitle>{t("What you used this season (whole farm)")}</CardTitle>
          <div className="grid grid-cols-2 gap-3">
            <Field label={t("Land (acres)")} type="number" step="any" value={form.acres} onChange={(e) => set("acres", parseFloat(e.target.value))} />
            <Field label={t("Yield (quintals per acre)")} type="number" step="any" value={form.yield_q} onChange={(e) => set("yield_q", parseFloat(e.target.value))} />
            <Field label={t("Nitrogen (kg)")} type="number" step="any" value={form.nitrogen_kg} onChange={(e) => set("nitrogen_kg", parseFloat(e.target.value))} />
            <Field label={t("Phosphorus (kg)")} type="number" step="any" value={form.phosphate_kg} onChange={(e) => set("phosphate_kg", parseFloat(e.target.value))} />
            <Field label={t("Potash (kg)")} type="number" step="any" value={form.potash_kg} onChange={(e) => set("potash_kg", parseFloat(e.target.value))} />
            <Field label={t("Pump electricity (units)")} type="number" step="any" value={form.electricity_kwh} onChange={(e) => set("electricity_kwh", parseFloat(e.target.value))} />
            <Field label={t("Diesel (litres)")} type="number" step="any" value={form.diesel_litre} onChange={(e) => set("diesel_litre", parseFloat(e.target.value))} />
            <Field label={t("Water (1 = 1,000 litres)")} type="number" step="any" value={form.irrigation_m3} onChange={(e) => set("irrigation_m3", parseFloat(e.target.value))} />
          </div>
          <div className="mt-4">
            <div className="mb-2 text-xs font-medium text-slate-500 dark:text-slate-400">{t("Good practices you follow")}</div>
            <div className="flex flex-wrap gap-2">
              {PRACTICES.map(([k, label]) => (
                <button key={k} onClick={() => toggle(k)}
                  className={`rounded-lg px-3 py-1.5 text-xs font-semibold ring-1 transition ${practices.includes(k)
                    ? "bg-brand-500/20 text-brand-600 ring-brand-500/40 dark:text-brand-300"
                    : "bg-black/5 text-slate-500 ring-transparent dark:bg-white/5 dark:text-slate-400"}`}>
                  {t(label)}
                </button>
              ))}
            </div>
          </div>
          <div className="mt-4"><Button onClick={() => run()} disabled={loading}>{loading ? t("Please wait…") : t("Show my score")}</Button></div>
        </Card>

        <Card delay={0.05}>
          <CardTitle right={data ? <Badge tone={idxTone}>{t(data.rating)}</Badge> : undefined}>{t("Result")}</CardTitle>
          {loading && <Skeleton className="h-56 w-full" />}
          {error && <ErrorState>{error}</ErrorState>}
          {!loading && !error && !data && <Placeholder>{t("Fill in the form to see your score.")}</Placeholder>}
          {data && (
            <div className="space-y-3">
              <div>
                <div className="font-display text-4xl font-extrabold text-brand-500">{idx}<span className="text-lg text-slate-400">/100</span></div>
                <div className="text-sm text-slate-500 dark:text-slate-400">{data.total_emissions_kg_co2e} kg CO₂e · {data.carbon_intensity_kg_co2e_per_tonne} kg/t{data.water_footprint_m3_per_tonne ? ` · ${data.water_footprint_m3_per_tonne} m³/t` : ""}</div>
              </div>
              <div>
                <div className="mb-1 text-xs font-semibold uppercase tracking-wide text-slate-400">{t("Where the pollution comes from (kg CO₂e)")}</div>
                {data.emission_breakdown.map((b: any) => (
                  <MetricBar key={b.source} label={t(SOURCE[b.source] ?? b.source)} value={b.emissions_kg_co2e} max={maxE} fmt={(n) => String(Math.round(n))} />
                ))}
              </div>
              {data.carbon_credit.potential_tco2e_per_year > 0 && (
                <div className="rounded-xl border border-brand-500/30 bg-brand-500/10 p-3 text-sm">
                  <span className="font-semibold text-brand-600 dark:text-brand-300">{t("Your good practices can save about {n} tonnes of CO₂ a year.", { n: data.carbon_credit.potential_tco2e_per_year })}</span>
                </div>
              )}
              <div className="rounded-xl border border-slate-200/60 bg-white/40 p-3 text-sm text-slate-600 dark:border-white/10 dark:bg-white/[0.03] dark:text-slate-300">
                {data.recommendations.map((r: any, i: number) => <div key={i}>🌿 {t(r.description)}</div>)}
              </div>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
