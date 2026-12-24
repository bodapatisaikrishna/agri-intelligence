import { Link } from "react-router-dom";
import { ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, CartesianGrid } from "recharts";
import { Card, CardTitle, StatCard, Badge, Skeleton, ErrorState } from "../components/ui";
import { useTheme } from "../lib/theme";
import { useLang } from "../lib/i18n";
import { useFarm } from "../lib/farm";
import { useLoad } from "../lib/useLoad";
import { api } from "../lib/api";
import { inr, toHa } from "../lib/units";
import { ALERT_NAME, alertDetail } from "../lib/weatherText";
import { NAV } from "../nav";

const SEASON = { kharif: "Kharif season", rabi: "Rabi season", zaid: "Zaid (summer) season" };

export default function Dashboard() {
  const { theme } = useTheme();
  const lang = useLang();
  const { t, day } = lang;
  const { farm, crop, season } = useFarm();

  const wx = useLoad("weather", () => api.get("/weather", { lat: farm.lat, lon: farm.lon, days: 7 }));
  const mandi = useLoad("mandi", () => api.get("/india/mandi-prices", { crop: crop.id, state: farm.state, district: farm.district }));
  const msp = useLoad("msp", () => api.get("/india/msp", { crop: crop.id }));
  const schemes = useLoad("schemes", () =>
    api.post("/eligible-schemes", { landholding_ha: toHa(farm.acres), crop: crop.module_crop, state: farm.state }));

  const daily = wx.data?.daily;
  const rain = daily ? daily.dates.map((d: string, i: number) => ({ day: day(d), rain: daily.precip_mm[i] })) : [];
  const rainTotal = daily ? Math.round(daily.precip_mm.reduce((a: number, b: number) => a + (b ?? 0), 0)) : 0;
  const axis = theme === "dark" ? "#7c9486" : "#64748b";
  const show = (s: { loading: boolean; error: string | null }, value: React.ReactNode) =>
    s.loading ? "…" : s.error ? "—" : value;

  return (
    <div className="space-y-5">
      <div>
        <h1 className="font-display text-2xl font-extrabold tracking-tight text-slate-800 dark:text-white">{t("Namaste! Your farm today")}</h1>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">{t(SEASON[season])}</p>
      </div>

      <div className="grid grid-cols-2 gap-4 xl:grid-cols-4">
        <StatCard label={t("Mandi price, per quintal")} accent="brand"
          value={show(mandi, mandi.data?.typical_price ? inr(mandi.data.typical_price) : t("Not reported"))}
          sub={mandi.error ? t("Price service is not answering") : mandi.data?.typical_price
            ? `${t(mandi.data.typical_price_area === "district" ? "Your district" : "Your state")} · ${day(mandi.data.latest_date)}` : undefined} />
        <StatCard label={t("Government support price (MSP)")} accent="amber" delay={0.03}
          value={show(msp, msp.data?.current ? inr(msp.data.current.price) : t("No MSP"))}
          sub={msp.data?.current ? t("per quintal") : undefined} />
        <StatCard label={t("Today")} accent="amber" delay={0.06}
          value={show(wx, daily && `${Math.round(daily.temp_max_c[0])}° / ${Math.round(daily.temp_min_c[0])}°`)}
          sub={wx.data ? t("day / night") : undefined} />
        <StatCard label={t("Rain in 7 days")} accent="sky" delay={0.09} value={show(wx, `${rainTotal} mm`)} />
      </div>

      <div className="grid grid-cols-1 gap-5 xl:grid-cols-2">
        <Card>
          <CardTitle>{t("Weather warnings")}</CardTitle>
          {wx.loading && <Skeleton className="h-24 w-full" />}
          {wx.error && <ErrorState>{t("Weather is not available now. Please try again later.")}</ErrorState>}
          <div className="space-y-3">
            {wx.data?.alerts.map((a: any) => (
              <div key={a.type}>
                <div className="flex items-center gap-2">
                  {a.type !== "none" && <Badge tone={a.level}>{t(a.level)}</Badge>}
                  <span className="text-sm font-semibold text-slate-800 dark:text-white">{t(ALERT_NAME[a.type] ?? a.type)}</span>
                </div>
                <p className="mt-1 text-sm text-slate-600 dark:text-slate-300">{alertDetail(a, lang)} {t(a.recommendation)}</p>
              </div>
            ))}
          </div>
        </Card>

        <Card delay={0.05}>
          <CardTitle>{t("Rain forecast (mm)")}</CardTitle>
          {wx.loading && <Skeleton className="h-44 w-full" />}
          {daily && (rainTotal === 0
            ? <p className="text-sm text-slate-600 dark:text-slate-300">{t("No rain expected in the next 7 days.")}</p>
            : (
              <ResponsiveContainer width="100%" height={190}>
                <BarChart data={rain} margin={{ left: -18, right: 6, top: 6 }}>
                  <CartesianGrid stroke={theme === "dark" ? "rgba(255,255,255,0.06)" : "rgba(0,0,0,0.06)"} vertical={false} />
                  <XAxis dataKey="day" stroke={axis} fontSize={12} tickLine={false} axisLine={false} />
                  <YAxis stroke={axis} fontSize={12} tickLine={false} axisLine={false} />
                  <Tooltip cursor={{ fill: "rgba(56,189,248,0.08)" }}
                    contentStyle={{ background: theme === "dark" ? "#0c120f" : "#fff", border: "1px solid rgba(120,140,130,0.25)", borderRadius: 12, fontSize: 12 }} />
                  <Bar dataKey="rain" name={t("Rain (mm)")} fill="#38bdf8" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ))}
        </Card>
      </div>

      {schemes.data && (
        <Card delay={0.08}>
          <CardTitle>{t("Schemes you may get")}</CardTitle>
          <ul className="space-y-1 text-sm text-slate-700 dark:text-slate-200">
            {schemes.data.eligible_schemes.filter((s: any) => s.type === "income_support" || s.type === "credit").map((s: any) => (
              <li key={s.id}><b>{s.name}</b> — {t(s.benefit)}</li>
            ))}
          </ul>
          <Link to="/schemes" className="mt-3 inline-block text-sm font-semibold text-brand-600 underline dark:text-brand-300">{t("See all schemes")}</Link>
        </Card>
      )}

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
        {NAV.slice(1, 9).map((n) => (
          <Link key={n.path} to={n.path} className="glass flex flex-col items-center gap-2 p-4 text-center text-sm font-semibold text-slate-700 dark:text-slate-200">
            <n.icon className="h-6 w-6 text-brand-500" /> {t(n.label)}
          </Link>
        ))}
      </div>
    </div>
  );
}
