import { useState } from "react";
import { BarChart3, ExternalLink } from "lucide-react";
import { Card, CardTitle, PageHeader, SelectField, Placeholder, ErrorState, Skeleton, Badge, Button } from "../components/ui";
import { api } from "../lib/api";
import { useLoad } from "../lib/useLoad";
import { useLang } from "../lib/i18n";
import { useFarm } from "../lib/farm";
import { inr } from "../lib/units";

const FIRST = 15;
const GRADE: Record<string, string> = {
  common: "Common", grade_a: "Grade A", hybrid: "Hybrid", maldandi: "Maldandi",
  medium_staple: "Medium staple", long_staple: "Long staple",
};

export default function Market() {
  const { t, day } = useLang();
  const { farm, crops, crop: mine } = useFarm();
  const [cropId, setCropId] = useState(mine.id);
  const [all, setAll] = useState(false);
  const crop = crops.find((c) => c.id === cropId)!;

  const msp = useLoad(crop.id, () => api.get("/india/msp", { crop: crop.id }));
  const mandi = useLoad(crop.id, () =>
    api.get("/india/mandi-prices", { crop: crop.id, state: farm.state, district: farm.district }));
  const m = mandi.data;
  const rows = m ? (all ? m.markets : m.markets.slice(0, FIRST)) : [];
  const grade = (g: string) => (GRADE[g] ? ` (${t(GRADE[g])})` : "");

  return (
    <div>
      <PageHeader icon={<BarChart3 className="h-6 w-6 text-brand-500" />} title={t("Mandi prices")}
        subtitle={t("Latest prices reported by government mandis, for 1 quintal (100 kg).")} />
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-[0.8fr_1.2fr]">
        <div className="space-y-5">
          <Card>
            <SelectField label={t("Crop")} value={cropId} onChange={(e) => { setCropId(e.target.value); setAll(false); }}>
              {crops.map((c) => <option key={c.id} value={c.id}>{t(c.name)}</option>)}
            </SelectField>
          </Card>

          <Card delay={0.05}>
            <CardTitle>{t("Government support price (MSP)")}</CardTitle>
            {msp.loading && <Skeleton className="h-20 w-full" />}
            {msp.error && <ErrorState>{msp.error}</ErrorState>}
            {msp.data && !msp.data.has_msp && <Placeholder>{t("The government does not set an MSP for this crop.")}</Placeholder>}
            {msp.data?.current && (
              <div className="space-y-1 text-sm text-slate-600 dark:text-slate-300">
                <div className="font-display text-3xl font-extrabold text-slate-800 dark:text-white">{inr(msp.data.current.price)}</div>
                <div>{t("per quintal, season {s}", { s: msp.data.current.marketing_season })}{grade(msp.data.current.grade)}</div>
                {msp.data.other_grades.map((g: any) => (
                  <div key={g.grade}>{t(GRADE[g.grade] ?? g.grade)}: <b>{inr(g.price)}</b></div>
                ))}
                {msp.data.next && (
                  <div className="pt-1 font-semibold text-brand-600 dark:text-brand-300">
                    {t("New price from {d}: {p}", { d: `${day(msp.data.next.from)} ${msp.data.next.from.slice(0, 4)}`, p: inr(msp.data.next.price) })}
                  </div>
                )}
                <a href={msp.data.current.source_url} target="_blank" rel="noopener"
                  className="inline-flex items-center gap-1 pt-1 text-xs text-brand-600 underline dark:text-brand-300">
                  {t("Government announcement")} <ExternalLink className="h-3 w-3" />
                </a>
              </div>
            )}
          </Card>

          {crop.world_commodity && <WorldTrend key={crop.id} commodity={crop.world_commodity} />}
        </div>

        <Card delay={0.05}>
          <CardTitle>{t("Mandis in {s}", { s: farm.state })}</CardTitle>
          {mandi.loading && <><Skeleton className="h-56 w-full" /><p className="mt-2 text-xs text-slate-500">{t("Asking the government price service…")}</p></>}
          {mandi.error && (
            <div className="space-y-3"><ErrorState>{t("The government price service is not answering. Please try again later.")}</ErrorState>
              <Button onClick={mandi.reload}>{t("Try again")}</Button></div>
          )}
          {m && !m.markets.length && <Placeholder>{t(m.backup ? "No mandi in your state has reported this crop today. Older prices are not available right now." : "No mandi in your state reported this crop in the last 7 days.")}</Placeholder>}
          {m && m.markets.length > 0 && (
            <>
              <div className="mb-3">
                <div className="text-sm text-slate-500 dark:text-slate-400">
                  {m.typical_price_area === "district" ? t("Middle price in your district") : t("Middle price in your state (none reported in your district)")}
                </div>
                <div className="font-display text-3xl font-extrabold text-brand-600 dark:text-brand-300">{inr(m.typical_price)}</div>
              </div>
              <ul className="divide-y divide-slate-200/60 dark:divide-white/5">
                {rows.map((r: any, i: number) => (
                  <li key={i} className="flex items-center justify-between gap-3 py-2.5">
                    <div className="min-w-0">
                      <div className="truncate text-sm font-semibold text-slate-800 dark:text-white">{r.market}</div>
                      <div className="text-xs text-slate-500 dark:text-slate-400">{r.district} · {r.variety} · {day(r.date)}</div>
                      <div className="mt-1 flex flex-wrap gap-1 empty:hidden">
                        {r.in_your_district && <Badge tone="info">{t("Your district")}</Badge>}
                        {r.below_msp && <Badge tone="high">{t("Below MSP")}</Badge>}
                      </div>
                    </div>
                    <div className="shrink-0 font-display text-lg font-bold tabular-nums text-slate-800 dark:text-white">{inr(r.price)}</div>
                  </li>
                ))}
              </ul>
              {m.markets.length > FIRST && !all && (
                <button onClick={() => setAll(true)} className="mt-2 w-full rounded-xl bg-black/5 py-2.5 text-sm font-semibold text-brand-600 dark:bg-white/5 dark:text-brand-300">
                  {t("Show all {n} mandis", { n: m.markets.length })}
                </button>
              )}
              {m.markets.some((r: any) => r.below_msp) && (
                <p className="mt-3 text-sm text-slate-600 dark:text-slate-300">{t("If your mandi price is below MSP, ask about the nearest government buying centre before you sell.")}</p>
              )}
              <p className="mt-3 text-xs text-slate-500 dark:text-slate-400">
                {t("Your price depends on quality and variety. Phone the mandi before you travel.")} {t("Source")}: {m.backup ? "Agmarknet, data.gov.in" : "Agmarknet"}.
              </p>
            </>
          )}
        </Card>
      </div>
    </div>
  );
}

function WorldTrend({ commodity }: { commodity: string }) {
  const { t } = useLang();
  const { data } = useLoad(commodity, () => api.get("/forecast-price", { commodity, months: 6 }));
  if (!data) return null;
  const pct = data.expected_change_pct_over_horizon;
  return (
    <Card delay={0.1}>
      <CardTitle>{t("World price direction")}</CardTitle>
      <p className="text-sm text-slate-600 dark:text-slate-300">
        {t("Our model expects the world price to change by {p}% in 6 months.", { p: (pct > 0 ? "+" : "") + pct })}
      </p>
      <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
        {t("This is a rough guess about world prices, not mandi prices. Do not decide when to sell from this alone.")}
      </p>
    </Card>
  );
}
