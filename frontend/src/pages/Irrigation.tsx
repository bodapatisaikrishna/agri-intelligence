import { useState } from "react";
import { Droplets } from "lucide-react";
import { Card, CardTitle, PageHeader, Button, Field, SelectField, StatCard, Placeholder, ErrorState, Skeleton } from "../components/ui";
import { api } from "../lib/api";
import { useAction } from "../lib/useAction";
import { useLang } from "../lib/i18n";
import { useFarm } from "../lib/farm";
import { toHa } from "../lib/units";

export default function Irrigation() {
  const { t, day } = useLang();
  const { farm, crop, crops } = useFarm();
  const [form, setForm] = useState({ crop: crop.module_crop, acres: farm.acres, stage: "mid", soil_type: "loamy", since: 0 });
  const { data, loading, error, run } = useAction(() => api.get("/irrigation-schedule", {
    crop: form.crop, lat: farm.lat, lon: farm.lon, area_ha: toHa(form.acres), days: 7, stage: form.stage, soil_type: form.soil_type, days_since_watering: form.since,
  }));
  const set = (k: string, v: any) => setForm((f) => ({ ...f, [k]: v }));

  return (
    <div>
      <PageHeader icon={<Droplets className="h-6 w-6 text-brand-500" />} title={t("Watering")}
        subtitle={t("When and how much to water in the next 7 days, from your weather forecast.")} />
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-[0.85fr_1.15fr]">
        <Card>
          <div className="space-y-3">
            <SelectField label={t("Crop")} value={form.crop} onChange={(e) => set("crop", e.target.value)}>
              {crops.map((c) => <option key={c.id} value={c.module_crop}>{t(c.name)}</option>)}
              <option value="sugarcane">{t("Sugarcane")}</option>
            </SelectField>
            <Field label={t("Land (acres)")} type="number" inputMode="decimal" min={0.01} step="any" value={form.acres}
              onChange={(e) => set("acres", parseFloat(e.target.value))} />
            <SelectField label={t("Crop stage")} value={form.stage} onChange={(e) => set("stage", e.target.value)}>
              <option value="initial">{t("Just sown")}</option>
              <option value="mid">{t("Growing or flowering")}</option>
              <option value="late">{t("Near harvest")}</option>
            </SelectField>
            <SelectField label={t("Soil")} value={form.soil_type} onChange={(e) => set("soil_type", e.target.value)}>
              <option value="sandy">{t("Sandy")}</option><option value="loamy">{t("Loamy (mixed)")}</option><option value="clay">{t("Clay or black soil")}</option>
            </SelectField>
            <SelectField label={t("When was the field last wet from watering or heavy rain?")} value={form.since} onChange={(e) => set("since", Number(e.target.value))}>
              <option value={0}>{t("Today")}</option>
              {[3, 7, 14, 21, 30].map((n) => <option key={n} value={n}>{t("About {n} days ago", { n })}</option>)}
            </SelectField>
          </div>
          <div className="mt-4"><Button onClick={() => run()} disabled={loading || !(form.acres > 0)}>{loading ? t("Please wait…") : t("Show watering plan")}</Button></div>
        </Card>

        <div className="space-y-5">
          {loading && <Card><Skeleton className="h-40 w-full" /></Card>}
          {error && <Card><ErrorState>{error}</ErrorState></Card>}
          {!loading && !error && !data && <Card><Placeholder>{t("Fill in the form to see your plan.")}</Placeholder></Card>}
          {data && !loading && (
            <>
              <div className="grid grid-cols-2 gap-4">
                <StatCard label={t("Water needed in 7 days")} value={`${data.total_irrigation_mm} mm`} sub={t("{n} litres in all", { n: Math.round(data.total_irrigation_liters).toLocaleString("en-IN") })} accent="sky" />
                <StatCard label={t("Times to water")} value={data.irrigation_events} />
              </div>
              <Card delay={0.05}>
                <CardTitle>{t("Day by day")}</CardTitle>
                {data.daily_plan.map((e: any) => (
                  <div key={e.date} className="flex items-center justify-between border-b border-slate-200/40 py-2.5 text-sm last:border-0 dark:border-white/5">
                    <span className="text-slate-600 dark:text-slate-300">{day(e.date)}</span>
                    <span className={e.irrigate ? "font-semibold text-sky-600 dark:text-sky-400" : "text-slate-500"}>
                      {e.irrigate ? t("Water: {n} mm", { n: e.irrigation_mm }) : t("No watering needed")}
                    </span>
                  </div>
                ))}
                <p className="mt-3 text-xs text-slate-500 dark:text-slate-400">
                  {t("The plan counts the heat and rain since the field was last wet. Check the soil by hand before watering.")}
                  {data.uses_general_crop_values && " " + t("We do not have exact values for this crop, so general values are used.")}
                </p>
              </Card>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
