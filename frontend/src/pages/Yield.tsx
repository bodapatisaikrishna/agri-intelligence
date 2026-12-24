import { useState } from "react";
import { TrendingUp } from "lucide-react";
import { Card, CardTitle, PageHeader, SelectField, ErrorState, Placeholder, Skeleton } from "../components/ui";
import { api } from "../lib/api";
import { useLoad } from "../lib/useLoad";
import { useLang } from "../lib/i18n";
import { useFarm } from "../lib/farm";
import { quintalsPerAcre } from "../lib/units";

interface Season {
  season: "kharif" | "rabi" | "zaid" | "all_year";
  yield_t_ha: number; lowest_year_t_ha: number; highest_year_t_ha: number; from_year: number; to_year: number;
}
interface Average { area: "district" | "state" | null; seasons: Season[] }

const SEASON = { kharif: "Kharif season", rabi: "Rabi season", zaid: "Zaid (summer) season", all_year: "Whole year" };
// The form of the crop that is weighed, where it could be misread.
const FORM: Record<string, string> = {
  paddy: "Weight of paddy, not milled rice.", cotton: "Weight of raw cotton (kapas).", jute: "Weight of dry jute fibre.",
};

export default function Yield() {
  const { t } = useLang();
  const { farm, crop, crops } = useFarm();
  const [id, setId] = useState(crop.id);
  const query = new URLSearchParams({ crop: id, state: farm.state, district: farm.district }).toString();
  const { data, loading, error } = useLoad<Average>(query, () => api.get(`/india/yield?${query}`));
  const q = (v: number) => quintalsPerAcre(v).toFixed(1);

  return (
    <div>
      <PageHeader icon={<TrendingUp className="h-6 w-6 text-brand-500" />} title={t("Average yield")}
        subtitle={t("What farms in your area got in past years, to compare with your own yield.")} />
      <Card className="max-w-xl">
        <SelectField label={t("Crop")} value={id} onChange={(e) => setId(e.target.value)}>
          {crops.map((c) => <option key={c.id} value={c.id}>{t(c.name)}</option>)}
        </SelectField>
        <div className="mt-5">
          {loading && <Skeleton className="h-24 w-full" />}
          {error && <ErrorState>{error}</ErrorState>}
          {data && !data.area && <Placeholder>{t("The government records have no yield for this crop in your area.")}</Placeholder>}
          {data?.area && (
            <>
              <CardTitle>{data.area === "district" ? t("Average in {d}", { d: farm.district }) : t("Average in {d}", { d: farm.state })}</CardTitle>
              {data.area === "state" && (
                <p className="mb-3 text-sm text-amber-700 dark:text-amber-300">{t("There is no record for your district, so this is the average of your whole state.")}</p>
              )}
              <div className="divide-y divide-slate-200/60 dark:divide-white/5">
                {data.seasons.map((s) => (
                  <div key={s.season} className="py-3 first:pt-0">
                    <div className="text-sm font-semibold text-slate-700 dark:text-slate-200">{t(SEASON[s.season])}</div>
                    <div className="font-display text-4xl font-extrabold text-brand-600 dark:text-brand-300">{q(s.yield_t_ha)}</div>
                    <div className="text-sm text-slate-600 dark:text-slate-300">{t("quintals per acre")}</div>
                    <div className="mt-1 text-sm text-slate-600 dark:text-slate-300">
                      {t("Worst year {a}, best year {b} (from {x} to {y})", { a: q(s.lowest_year_t_ha), b: q(s.highest_year_t_ha), x: s.from_year, y: s.to_year })}
                    </div>
                  </div>
                ))}
              </div>
              {FORM[id] && <p className="mt-2 text-sm text-slate-600 dark:text-slate-300">{t(FORM[id])}</p>}
              <p className="mt-3 text-sm text-slate-600 dark:text-slate-300">
                {t("This is not a forecast for your field. These records are old, and many farms get more now. Your variety, soil and water also change the yield.")}
              </p>
              <p className="mt-3 text-xs text-slate-500 dark:text-slate-400">{t("Source")}: Ministry of Agriculture, data.gov.in.</p>
            </>
          )}
        </div>
      </Card>
    </div>
  );
}
