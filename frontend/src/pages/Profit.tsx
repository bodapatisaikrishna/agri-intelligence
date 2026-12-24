import { useState } from "react";
import { Wallet } from "lucide-react";
import { Card, CardTitle, PageHeader, Button, Field, Placeholder, ErrorState, Skeleton } from "../components/ui";
import { api } from "../lib/api";
import { useAction } from "../lib/useAction";
import { useLoad } from "../lib/useLoad";
import { useLang } from "../lib/i18n";
import { useFarm } from "../lib/farm";
import { ACRES_PER_HA, inr, quintalsPerAcre, toHa, tonnesPerHa } from "../lib/units";

const COSTS = { seed: "Seed", fertilizer: "Fertilizer", labor: "Labour", machinery: "Tractor and machines", irrigation: "Water", transport: "Transport" };
type CostKey = keyof typeof COSTS;
// Rough all-India starting points per acre; the farmer is asked to change them.
const START: Record<CostKey, string> = { seed: "1600", fertilizer: "3200", labor: "6100", machinery: "2800", irrigation: "2000", transport: "1200" };

export default function Profit() {
  const { t } = useLang();
  const { farm, crop } = useFarm();
  const [acres, setAcres] = useState(String(farm.acres));
  const [yieldQ, setYieldQ] = useState("");
  const [typed, setTyped] = useState<string | null>(null);
  const [costs, setCosts] = useState(START);
  const { data, loading, error, run } = useAction((b) => api.post("/analyze-profit", b));

  const mandi = useLoad("mandi", () => api.get("/india/mandi-prices", { crop: crop.id, state: farm.state, district: farm.district }));
  const suggested = mandi.data?.typical_price;
  const price = typed ?? (suggested ? String(suggested) : "");

  const num = (s: string) => parseFloat(s);
  const ready = num(acres) > 0 && num(yieldQ) > 0 && num(price) > 0 && Object.values(costs).every((c) => num(c) >= 0);
  const analyse = () => run({
    area_ha: toHa(num(acres)), price_per_ton: num(price) * 10, expected_yield_t_ha: tonnesPerHa(num(yieldQ)),
    costs_per_ha: Object.fromEntries(Object.entries(costs).map(([k, v]) => [k, num(v) * ACRES_PER_HA])),
  });

  return (
    <div>
      <PageHeader icon={<Wallet className="h-6 w-6 text-brand-500" />} title={t("Profit")}
        subtitle={t("What you may earn from {c} after costs.", { c: t(crop.name) })} />
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-[0.9fr_1.1fr]">
        <Card>
          <div className="space-y-3">
            <Field label={t("Land (acres)")} type="number" inputMode="decimal" min={0.01} step="any" value={acres} onChange={(e) => setAcres(e.target.value)} />
            <Field label={t("Expected yield (quintals per acre)")} type="number" inputMode="decimal" min={0} step="any" value={yieldQ}
              placeholder={t("Use last year's yield")} onChange={(e) => setYieldQ(e.target.value)} />
            <Field label={t("Selling price (₹ per quintal)")} type="number" inputMode="decimal" min={0} step="any" value={price} onChange={(e) => setTyped(e.target.value)} />
            {typed === null && suggested && (
              <p className="text-xs text-slate-500 dark:text-slate-400">{t(mandi.data.typical_price_area === "district" ? "This is the latest mandi price in your district." : "This is the latest mandi price in your state.")}</p>
            )}
            <div className="pt-1 text-sm font-semibold text-slate-700 dark:text-slate-200">{t("Your costs (₹ per acre)")}</div>
            <p className="text-xs text-slate-500 dark:text-slate-400">{t("These are rough figures. Change them to what you really spend.")}</p>
            <div className="grid grid-cols-2 gap-3">
              {(Object.keys(COSTS) as CostKey[]).map((k) => (
                <Field key={k} label={t(COSTS[k])} type="number" inputMode="decimal" min={0} step="any" value={costs[k]}
                  onChange={(e) => setCosts((c) => ({ ...c, [k]: e.target.value }))} />
              ))}
            </div>
          </div>
          <div className="mt-4"><Button onClick={analyse} disabled={loading || !ready}>{loading ? t("Please wait…") : t("Show my profit")}</Button></div>
        </Card>

        <Card delay={0.05}>
          <CardTitle>{t("Result")}</CardTitle>
          {loading && <Skeleton className="h-48 w-full" />}
          {error && <ErrorState>{error}</ErrorState>}
          {!loading && !error && !data && <Placeholder>{t("Enter your yield and price to see your profit.")}</Placeholder>}
          {data && !loading && (
            <div>
              <div className="text-sm text-slate-500 dark:text-slate-400">{data.net_profit >= 0 ? t("Profit") : t("Loss")}</div>
              <div className={`font-display text-4xl font-extrabold ${data.net_profit >= 0 ? "text-brand-600 dark:text-brand-300" : "text-rose-500"}`}>{inr(Math.abs(data.net_profit))}</div>
              <div className="mt-4 text-sm">
                <Row label={t("Money from sale")} value={inr(data.revenue)} bold />
                <Row label={t("Total cost")} value={inr(data.total_cost)} bold />
                {data.cost_breakdown.map((c: any) => <Row key={c.item} label={t(COSTS[c.item as CostKey] ?? c.item)} value={inr(c.total_cost)} />)}
                <div className="my-2 border-t border-slate-200/60 dark:border-white/10" />
                <p className="text-slate-600 dark:text-slate-300">
                  {t("To cover your costs you need at least {q} quintals per acre at this price, or {p} per quintal at this yield.", {
                    q: quintalsPerAcre(data.break_even_yield_t_ha ?? 0).toFixed(1), p: inr((data.break_even_price_per_ton ?? 0) / 10) })}
                </p>
              </div>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}

function Row({ label, value, bold }: { label: string; value: string; bold?: boolean }) {
  return (
    <div className={`flex items-center justify-between py-1 ${bold ? "font-semibold text-slate-800 dark:text-white" : "pl-3 text-slate-500 dark:text-slate-400"}`}>
      <span>{label}</span><span className="tabular-nums">{value}</span>
    </div>
  );
}
