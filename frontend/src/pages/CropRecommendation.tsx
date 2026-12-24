import { useEffect, useState } from "react";
import { Sprout } from "lucide-react";
import { Card, CardTitle, PageHeader, Button, Field, SelectField, Placeholder, ErrorState, Skeleton } from "../components/ui";
import { api } from "../lib/api";
import { useAction } from "../lib/useAction";
import { useLoad } from "../lib/useLoad";
import { useFarm } from "../lib/farm";
import { useLang } from "../lib/i18n";

const START = { N: 90, P: 42, K: 43, temperature: 20.9, humidity: 82, ph: 6.5, rainfall: 202.9 };
const SEASONS = { kharif: "Kharif season", rabi: "Rabi season", zaid: "Zaid (summer) season" };
const FIELDS: [string, string][] = [
  ["N", "Nitrogen (N)"], ["P", "Phosphorus (P)"], ["K", "Potash (K)"], ["ph", "Soil pH"],
  ["temperature", "Temperature (°C)"], ["humidity", "Humidity (%)"], ["rainfall", "Rain in a month (mm)"],
];

export default function CropRecommendation() {
  const { t } = useLang();
  const { farm, crops, season: now } = useFarm();
  const [season, setSeason] = useState<string>(now);
  const [form, setForm] = useState<Record<string, number>>(START);
  const climate = useLoad(`${farm.lat},${farm.lon}`, () => api.get("/india/climate", { lat: farm.lat, lon: farm.lon }));
  const usual = climate.data?.seasons[season];
  useEffect(() => {
    if (usual) setForm((f) => ({ ...f, temperature: usual.temperature_c, humidity: usual.humidity_pct, rainfall: usual.rain_mm_per_month }));
  }, [usual]);
  const { data, loading, error, run } = useAction((body) => api.post("/predict", body, { top_k: 5 }));
  const set = (k: string, v: string) => setForm((f) => ({ ...f, [k]: parseFloat(v) }));

  const recs = (data?.recommendations ?? []).filter((r: any) => r.confidence >= 0.01);
  const name = (id: string) => t(crops.find((c) => c.module_crop === id)?.name ?? id[0].toUpperCase() + id.slice(1));

  return (
    <div>
      <PageHeader icon={<Sprout className="h-6 w-6 text-brand-500" />} title={t("Which crop to grow")}
        subtitle={t("Crops that suit your soil and weather.")} />
      <div className="mb-5 rounded-xl border border-amber-500/40 bg-amber-500/10 px-4 py-3 text-sm text-amber-800 dark:text-amber-200">
        {t("Use this only as an idea. The computer learned from a small public data set, not from your district. Its N, P and K numbers are not the same as the kg on a Soil Health Card.")}
      </div>
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-[0.9fr_1.1fr]">
        <Card>
          <CardTitle>{t("Soil and weather")}</CardTitle>
          <div className="mb-3">
            <SelectField label={t("Season")} value={season} onChange={(e) => setSeason(e.target.value)}>
              {Object.entries(SEASONS).map(([id, label]) => <option key={id} value={id}>{t(label)}</option>)}
            </SelectField>
            <p className="mt-2 text-xs text-slate-500 dark:text-slate-400">
              {climate.loading ? t("Please wait…") : usual
                ? t("Temperature, humidity and rain are the 25-year averages for {d} (NASA). If you water your crop, your soil gets more than the rain shown.", { d: farm.district })
                : t("Could not get the usual weather for your district. Please fill in the numbers yourself.")}
            </p>
          </div>
          <div className="grid grid-cols-2 gap-3">
            {FIELDS.map(([k, label]) => (
              <Field key={k} label={t(label)} type="number" step="any" value={form[k]} onChange={(e) => set(k, e.target.value)} />
            ))}
          </div>
          <div className="mt-4"><Button onClick={() => run(form)} disabled={loading}>{loading ? t("Please wait…") : t("Show crops")}</Button></div>
        </Card>

        <Card delay={0.05}>
          <CardTitle>{t("Result")}</CardTitle>
          {loading && <div className="space-y-3">{[0, 1, 2].map((i) => <Skeleton key={i} className="h-20 w-full" />)}</div>}
          {error && <ErrorState>{error}</ErrorState>}
          {!loading && !error && recs.length === 0 && <Placeholder>{t("Fill in the form to see crops.")}</Placeholder>}
          {data?.input_check && !data.input_check.reliable && (
            <div className="mb-3 rounded-xl border border-amber-500/40 bg-amber-500/10 px-3 py-2 text-xs text-amber-700 dark:text-amber-300">
              ⚠️ {t("Some of these numbers are unusual, so the answer may be wrong. Please check them.")}
              {" "}({data.input_check.out_of_range.map((o: any) => `${o.feature}=${o.value}`).join(", ")})
            </div>
          )}
          <div className="space-y-3">
            {recs.map((rec: any) => (
              <div key={rec.rank} className="animate-fadeUp rounded-2xl border border-slate-200/60 bg-white/40 p-4 dark:border-white/10 dark:bg-white/[0.03]">
                <div className="flex items-baseline justify-between">
                  <span className="font-display text-lg font-bold text-slate-800 dark:text-white">
                    <span className="mr-1.5 text-brand-500">#{rec.rank}</span>{name(rec.crop)}
                  </span>
                  <span className="font-bold text-brand-500">{Math.round(rec.confidence * 100)}%</span>
                </div>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
}
