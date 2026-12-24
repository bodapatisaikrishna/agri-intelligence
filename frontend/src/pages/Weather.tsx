import { CloudSun } from "lucide-react";
import { ResponsiveContainer, AreaChart, Area, XAxis, YAxis, Tooltip, CartesianGrid } from "recharts";
import { Card, CardTitle, PageHeader, ErrorState, Skeleton, Badge } from "../components/ui";
import { api } from "../lib/api";
import { useLoad } from "../lib/useLoad";
import { useLang } from "../lib/i18n";
import { useFarm } from "../lib/farm";
import { ALERT_NAME, alertDetail } from "../lib/weatherText";
import { useTheme } from "../lib/theme";

export default function Weather() {
  const { theme } = useTheme();
  const lang = useLang();
  const { t, day } = lang;
  const { farm } = useFarm();
  const { data, loading, error } = useLoad("weather", () => api.get("/weather", { lat: farm.lat, lon: farm.lon, days: 7 }));

  const series = data ? data.daily.dates.map((dt: string, i: number) => ({
    day: day(dt), max: data.daily.temp_max_c[i], min: data.daily.temp_min_c[i], rain: data.daily.precip_mm[i],
  })) : [];
  const axis = theme === "dark" ? "#7c9486" : "#64748b";
  const grid = theme === "dark" ? "rgba(255,255,255,0.06)" : "rgba(0,0,0,0.06)";

  return (
    <div>
      <PageHeader icon={<CloudSun className="h-6 w-6 text-brand-500" />} title={t("Weather")}
        subtitle={t("Next 7 days near {d}.", { d: farm.district })} />
      <div>
        <Card delay={0.05}>
          <CardTitle right={data ? <Badge tone={data.overall_risk}>{t(data.overall_risk)}</Badge> : undefined}>{t("Forecast and warnings")}</CardTitle>
          {loading && <Skeleton className="h-56 w-full" />}
          {error && <ErrorState>{t("Weather is not available now. Please try again later.")}</ErrorState>}
          {data && (
            <div className="space-y-4">
              <ResponsiveContainer width="100%" height={180}>
                <AreaChart data={series} margin={{ left: -20, right: 6, top: 6 }}>
                  <defs>
                    <linearGradient id="wmax" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor="#f59e0b" stopOpacity={0.4} /><stop offset="100%" stopColor="#f59e0b" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid stroke={grid} vertical={false} />
                  <XAxis dataKey="day" stroke={axis} fontSize={11} tickLine={false} axisLine={false} />
                  <YAxis stroke={axis} fontSize={11} tickLine={false} axisLine={false} />
                  <Tooltip contentStyle={{ background: theme === "dark" ? "#0c120f" : "#fff", border: "1px solid rgba(120,140,130,0.25)", borderRadius: 12, fontSize: 12 }} />
                  <Area type="monotone" dataKey="max" stroke="#f59e0b" strokeWidth={2} fill="url(#wmax)" name={t("Day °C")} />
                  <Area type="monotone" dataKey="min" stroke="#38bdf8" strokeWidth={2} fillOpacity={0} name={t("Night °C")} />
                </AreaChart>
              </ResponsiveContainer>

              <div className="grid grid-cols-4 gap-2 sm:grid-cols-7">
                {series.map((d: any) => (
                  <div key={d.day} className="rounded-xl border border-slate-200/60 bg-white/40 p-2 text-center dark:border-white/10 dark:bg-white/[0.03]">
                    <div className="text-[10px] text-slate-400">{d.day}</div>
                    <div className="text-xs font-bold text-slate-800 dark:text-white">{Math.round(d.max)}°/{Math.round(d.min)}°</div>
                    <div className="text-[10px] text-sky-500">{d.rain}mm</div>
                  </div>
                ))}
              </div>

              <div className="space-y-2">
                {data.alerts.map((a: any, i: number) => (
                  <div key={i} className="rounded-xl border border-slate-200/60 bg-white/40 p-3 dark:border-white/10 dark:bg-white/[0.03]">
                    <div className="flex items-center gap-2">{a.type !== "none" && <Badge tone={a.level}>{t(a.level)}</Badge>}
                      <span className="text-sm font-semibold text-slate-800 dark:text-white">{t(ALERT_NAME[a.type] ?? a.type)}</span></div>
                    <div className="mt-1 text-sm text-slate-600 dark:text-slate-300">{alertDetail(a, lang)}</div>
                    <div className="mt-1 text-sm text-slate-600 dark:text-slate-300">{t(a.recommendation)}</div>
                  </div>
                ))}
              </div>
              <p className="text-xs text-slate-500 dark:text-slate-400">{t("The forecast is for the main town of your district. Source: Open-Meteo.")}</p>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
