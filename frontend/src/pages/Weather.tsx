import { useState } from "react";
import { CloudSun } from "lucide-react";
import { ResponsiveContainer, AreaChart, Area, XAxis, YAxis, Tooltip, CartesianGrid } from "recharts";
import { Card, CardTitle, PageHeader, Button, Field, Placeholder, ErrorState, Skeleton, Badge } from "../components/ui";
import { api } from "../lib/api";
import { useAction } from "../lib/useAction";
import { useTheme } from "../lib/theme";

export default function Weather() {
  const { theme } = useTheme();
  const [lat, setLat] = useState(17.38);
  const [lon, setLon] = useState(78.48);
  const [days, setDays] = useState(7);
  const { data, loading, error, run } = useAction(() => api.get("/weather", { lat, lon, days }));

  const series = data ? data.daily.dates.map((dt: string, i: number) => ({
    day: dt.slice(5), max: data.daily.temp_max_c[i], min: data.daily.temp_min_c[i], rain: data.daily.precip_mm[i],
  })) : [];
  const axis = theme === "dark" ? "#7c9486" : "#64748b";
  const grid = theme === "dark" ? "rgba(255,255,255,0.06)" : "rgba(0,0,0,0.06)";

  return (
    <div>
      <PageHeader icon={<CloudSun className="h-6 w-6 text-brand-500" />} title="Weather Intelligence"
        subtitle="Hyperlocal forecast and agronomic risk alerts (Open-Meteo)." />
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-[0.8fr_1.2fr]">
        <Card>
          <CardTitle>Location</CardTitle>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Latitude" type="number" step="any" value={lat} onChange={(e) => setLat(parseFloat(e.target.value))} />
            <Field label="Longitude" type="number" step="any" value={lon} onChange={(e) => setLon(parseFloat(e.target.value))} />
          </div>
          <div className="mt-3"><Field label="Forecast days" type="number" min={1} max={16} value={days} onChange={(e) => setDays(parseInt(e.target.value))} /></div>
          <div className="mt-4"><Button onClick={() => run()} disabled={loading}>{loading ? "Fetching…" : "Get Forecast & Risks"}</Button></div>
          <p className="mt-2 text-xs text-slate-400">Powered by Open-Meteo (free, no key).</p>
        </Card>

        <Card delay={0.05}>
          <CardTitle right={data ? <Badge tone={data.overall_risk}>{data.overall_risk} risk</Badge> : undefined}>Forecast &amp; Alerts</CardTitle>
          {loading && <Skeleton className="h-56 w-full" />}
          {error && <ErrorState>{error}</ErrorState>}
          {!loading && !error && !data && <Placeholder>Enter a location to see the forecast.</Placeholder>}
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
                  <Area type="monotone" dataKey="max" stroke="#f59e0b" strokeWidth={2} fill="url(#wmax)" name="Max °C" />
                  <Area type="monotone" dataKey="min" stroke="#38bdf8" strokeWidth={2} fillOpacity={0} name="Min °C" />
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
                    <div className="flex items-center gap-2"><Badge tone={a.level}>{a.level}</Badge>
                      <span className="text-sm font-semibold capitalize text-slate-800 dark:text-white">{a.type.replace(/_/g, " ")}</span></div>
                    <div className="mt-1 text-sm text-slate-600 dark:text-slate-300">{a.detail}</div>
                    <div className="mt-1 text-xs text-slate-500 dark:text-slate-400">→ {a.recommendation}</div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
