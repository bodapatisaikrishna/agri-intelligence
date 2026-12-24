import { useState } from "react";
import { Landmark, ExternalLink } from "lucide-react";
import { Card, CardTitle, PageHeader, Field, ErrorState, Skeleton } from "../components/ui";
import { api } from "../lib/api";
import { useLoad } from "../lib/useLoad";
import { useLang } from "../lib/i18n";
import { useFarm } from "../lib/farm";
import { toHa } from "../lib/units";

const TOGGLES: [string, string][] = [
  ["wants_insurance", "I want crop insurance"], ["wants_irrigation", "I want drip or sprinkler"],
  ["wants_organic", "I am interested in organic farming"], ["has_kcc", "I already have a Kisan Credit Card"],
  ["is_income_tax_payer", "My family pays income tax"],
];

export default function Schemes() {
  const { t } = useLang();
  const { farm, crop } = useFarm();
  const [acres, setAcres] = useState(String(farm.acres));
  const [form, setForm] = useState<Record<string, boolean>>({ wants_insurance: true, wants_irrigation: false, wants_organic: false, has_kcc: false, is_income_tax_payer: false });
  const land = parseFloat(acres) > 0 ? parseFloat(acres) : 0;
  const { data, loading, error } = useLoad(JSON.stringify([land, form]), () =>
    api.post("/eligible-schemes", { ...form, landholding_ha: toHa(land), crop: crop.module_crop, state: farm.state }));

  return (
    <div>
      <PageHeader icon={<Landmark className="h-6 w-6 text-brand-500" />} title={t("Government schemes")}
        subtitle={t("Central and state schemes you may be able to get.")} />
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-[0.8fr_1.2fr]">
        <Card className="self-start">
          <Field label={t("Land (acres)")} type="number" inputMode="decimal" min={0} step="any" value={acres} onChange={(e) => setAcres(e.target.value)} />
          <div className="mt-4 space-y-1">
            {TOGGLES.map(([k, label]) => (
              <label key={k} className="flex cursor-pointer items-center gap-3 py-1.5 text-sm text-slate-700 dark:text-slate-200">
                <input type="checkbox" checked={form[k]} onChange={(e) => setForm((f) => ({ ...f, [k]: e.target.checked }))} className="h-5 w-5 accent-brand-500" />
                {t(label)}
              </label>
            ))}
          </div>
        </Card>

        <Card delay={0.05}>
          <CardTitle>{t("Schemes you may get")}</CardTitle>
          {loading && <Skeleton className="h-40 w-full" />}
          {error && <ErrorState>{error}</ErrorState>}
          <div className="space-y-3">
            {data?.eligible_schemes.map((s: any) => (
              <div key={s.id} className="rounded-2xl border border-slate-200/60 bg-white/40 p-4 dark:border-white/10 dark:bg-white/[0.03]">
                <div className="font-semibold text-slate-800 dark:text-white">{s.name}</div>
                <div className="mt-1 text-sm text-slate-600 dark:text-slate-300">{t(s.benefit)}</div>
                <div className="mt-2 text-sm text-slate-600 dark:text-slate-300"><b>{t("How to get it")}:</b> {t(s.how_to_apply)}</div>
                <a href={s.url} target="_blank" rel="noopener" className="mt-2 inline-flex items-center gap-1 text-sm font-semibold text-brand-600 underline dark:text-brand-300">
                  {t("Official website")} <ExternalLink className="h-3.5 w-3.5" />
                </a>
              </div>
            ))}
          </div>
          {data && <p className="mt-3 text-xs text-slate-500 dark:text-slate-400">
            {t("Amounts and rules change, and payments can be late. Check the official website or your agriculture office. State schemes are listed only for Telangana, Andhra Pradesh, Maharashtra, Madhya Pradesh and Odisha so far.")}
          </p>}
        </Card>
      </div>
    </div>
  );
}
