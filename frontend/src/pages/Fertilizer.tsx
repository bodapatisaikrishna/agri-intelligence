import { useEffect, useState } from "react";
import { FlaskConical, Leaf } from "lucide-react";
import { Card, CardTitle, PageHeader, Button, Field, SelectField, Placeholder, ErrorState, Skeleton } from "../components/ui";
import { api } from "../lib/api";
import { useAction } from "../lib/useAction";
import { useLang } from "../lib/i18n";
import { useFarm } from "../lib/farm";
import { inr, perAcre, toHa } from "../lib/units";

const NUTRIENTS = [["N", "Nitrogen (N)"], ["P2O5", "Phosphorus (P)"], ["K2O", "Potash (K)"]] as const;
const BAG_KG: Record<string, number> = { Urea: 45, DAP: 50, MOP: 50 };

export default function Fertilizer() {
  const { t } = useLang();
  const { farm, crop, crops } = useFarm();
  const [known, setKnown] = useState<string[]>([]);
  const [chosen, setChosen] = useState(crop.module_crop);
  const [acres, setAcres] = useState(farm.acres);
  const [rating, setRating] = useState<Record<string, string>>({ N: "medium", P2O5: "medium", K2O: "medium" });
  const { data, loading, error, run } = useAction((b) => api.post("/recommend-fertilizer", b));

  useEffect(() => { api.get("/fertilizer-crops").then((d) => setKnown(d.crops)).catch(() => {}); }, []);

  const label = (id: string) => {
    const c = crops.find((x) => x.module_crop === id);
    return t(c ? c.name : id[0].toUpperCase() + id.slice(1));
  };
  const unsupported = known.length > 0 && !known.includes(chosen);
  // Potash prices could not be confirmed, so only urea and DAP are costed.
  const costed = data?.fertilizer_plan.filter((p: any) => p.product !== "MOP") ?? [];

  return (
    <div>
      <PageHeader icon={<FlaskConical className="h-6 w-6 text-brand-500" />} title={t("Fertilizer")}
        subtitle={t("How many bags of urea, DAP and potash your crop needs.")} />
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-[0.9fr_1.1fr]">
        <Card>
          <div className="space-y-3">
            <SelectField label={t("Crop")} value={unsupported ? "" : chosen} onChange={(e) => setChosen(e.target.value)}>
              {unsupported && <option value="">{t("Choose")}</option>}
              {(known.length ? known : [chosen]).map((c) => <option key={c} value={c}>{label(c)}</option>)}
            </SelectField>
            {unsupported && <p className="text-sm text-amber-700 dark:text-amber-300">{t("We do not have a fertilizer dose for {c}. Ask your Krishi Vigyan Kendra.", { c: t(crop.name) })}</p>}
            <Field label={t("Land (acres)")} type="number" inputMode="decimal" min={0.01} step="any" value={acres} onChange={(e) => setAcres(parseFloat(e.target.value))} />
            <div className="text-sm text-slate-600 dark:text-slate-300">{t("What does your Soil Health Card say? If you have no card, keep Medium.")}</div>
            {NUTRIENTS.map(([k, name]) => (
              <SelectField key={k} label={t(name)} value={rating[k]} onChange={(e) => setRating((r) => ({ ...r, [k]: e.target.value }))}>
                <option value="low">{t("Low")}</option><option value="medium">{t("Medium")}</option><option value="high">{t("High")}</option>
              </SelectField>
            ))}
          </div>
          <div className="mt-4"><Button disabled={loading || unsupported || !(acres > 0)}
            onClick={() => run({ crop: chosen, area_ha: toHa(acres), soil_rating: rating })}>{loading ? t("Please wait…") : t("Show fertilizer plan")}</Button></div>
        </Card>

        <Card delay={0.05}>
          <CardTitle>{t("Fertilizer plan")}</CardTitle>
          {loading && <Skeleton className="h-48 w-full" />}
          {error && <ErrorState>{error}</ErrorState>}
          {!loading && !error && !data && <Placeholder>{t("Fill in the form to see your plan.")}</Placeholder>}
          {data && !loading && (
            <div className="space-y-4 text-sm text-slate-600 dark:text-slate-300">
              <div className="font-semibold text-slate-800 dark:text-white">{label(data.crop)} · {t("{n} acres", { n: +(data.area_ha * 2.471).toFixed(2) })}</div>
              {data.fertilizer_plan.map((p: any) => (
                <div key={p.product} className="flex items-center justify-between border-b border-slate-200/60 pb-3 dark:border-white/10">
                  <div>
                    <div className="font-semibold text-slate-800 dark:text-white">{p.product === "MOP" ? t("Potash (MOP)") : t(p.product)}</div>
                    <div className="text-xs">{t("{n} kg per acre", { n: Math.round(perAcre(p.dose_kg_per_ha)) })}</div>
                  </div>
                  <div className="text-right">
                    <div className="font-display text-lg font-bold text-slate-800 dark:text-white">{t("{n} bags", { n: (p.total_kg / BAG_KG[p.product]).toFixed(1) })}</div>
                    <div className="text-xs">{t("{n} kg in all", { n: Math.round(p.total_kg) })}</div>
                  </div>
                </div>
              ))}
              {costed.length > 0 && <div className="font-semibold">{t("Urea and DAP cost about {p}. Ask the shop for the potash price.", { p: inr(costed.reduce((a: number, p: any) => a + p.est_cost, 0)) })}</div>}
              <div>
                <div className="mb-1 font-semibold text-slate-800 dark:text-white">{t("When to apply")}</div>
                <ul className="ml-4 list-disc space-y-0.5">{data.application_timing.map((s: string) => <li key={s}>{t(s)}</li>)}</ul>
              </div>
              <div className="flex items-start gap-2"><Leaf className="mt-0.5 h-4 w-4 shrink-0 text-brand-500" />
                <span>{t("Farmyard manure (about 2 tonnes per acre) and green manure such as dhaincha or sunhemp also feed the soil.")}</span></div>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                {t("This is a general guide. For low or high soil it changes the dose by one quarter, which is a rule of thumb. If your Soil Health Card prints a dose for your crop, follow the card.")}
              </p>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
