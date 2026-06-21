import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import {
  ResponsiveContainer, AreaChart, Area, BarChart, Bar, LineChart, Line,
  XAxis, YAxis, Tooltip, CartesianGrid,
} from "recharts";
import { Sparkles, CloudSun, Sprout, Droplets } from "lucide-react";
import { Card, CardTitle, StatCard, Badge } from "../components/ui";
import { useTheme } from "../lib/theme";
import { api } from "../lib/api";
import { yieldTrend, rainfallForecast, marketPriceTrend, waterConsumption, recentActivities } from "../data/sample";

export default function Dashboard() {
  const { theme } = useTheme();
  const grid = theme === "dark" ? "rgba(255,255,255,0.06)" : "rgba(0,0,0,0.06)";
  const axis = theme === "dark" ? "#7c9486" : "#64748b";
  const tip = {
    background: theme === "dark" ? "#0c120f" : "#fff",
    border: "1px solid rgba(120,140,130,0.25)", borderRadius: 12, fontSize: 12,
  };

  const [kpis, setKpis] = useState<any | null>(null);
  useEffect(() => {
    api.post("/dashboard/farm", { lat: 17.38, lon: 78.48, crop: "rice", area_ha: 2 })
      .then((d) => setKpis(d.kpis)).catch(() => {});
  }, []);

  return (
    <div className="space-y-6">
      {/* Hero */}
      <motion.div
        initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.4 }}
        className="glass relative overflow-hidden p-6 sm:p-8"
      >
        <div className="pointer-events-none absolute -right-10 -top-10 h-48 w-48 rounded-full bg-gradient-to-br from-brand-400/30 to-sky-400/10 blur-2xl" />
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="mb-2 inline-flex items-center gap-2 rounded-full bg-brand-500/10 px-3 py-1 text-xs font-semibold text-brand-600 ring-1 ring-brand-500/20 dark:text-brand-300">
              <Sparkles className="h-3.5 w-3.5" /> AI recommendations ready
            </div>
            <h1 className="font-display text-2xl font-extrabold tracking-tight text-slate-800 dark:text-white sm:text-3xl">
              Good day, bkrish1 👋
            </h1>
            <p className="mt-1 max-w-xl text-sm text-slate-500 dark:text-slate-400">
              Your farm is in good shape. Weather risk is {kpis?.weather_risk ?? "low"} this week and your
              crop plan looks profitable. Here is today's overview.
            </p>
          </div>
          <div className="flex items-center gap-3 rounded-2xl bg-white/50 px-4 py-3 ring-1 ring-slate-200/70 dark:bg-white/5 dark:ring-white/10">
            <CloudSun className="h-9 w-9 text-amber-400" />
            <div>
              <div className="font-display text-xl font-bold text-slate-800 dark:text-white">31°C</div>
              <div className="text-xs text-slate-500 dark:text-slate-400">Clear · Hyderabad</div>
            </div>
          </div>
        </div>
      </motion.div>

      {/* Stat cards */}
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-3 xl:grid-cols-6">
        <StatCard label="Crop Health" value="92" sub="NDVI vigor" accent="brand" delay={0.02} />
        <StatCard label="Soil Health" value="78" sub="balanced NPK" accent="sky" delay={0.05} />
        <StatCard label="Yield Forecast" value="4.3 t/ha" sub="+5% YoY" accent="brand" delay={0.08} />
        <StatCard label="Water Efficiency" value={(kpis ? "+" : "") + "40%"} sub="vs naive" accent="sky" delay={0.11} />
        <StatCard label="Sustainability" value="71" sub="of 100" accent="amber" delay={0.14} />
        <StatCard label="Profit Forecast" value="₹43k" sub="ROI 51%" accent="brand" delay={0.17} />
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-2">
        <Card>
          <CardTitle>Yield Trend (t/ha)</CardTitle>
          <ResponsiveContainer width="100%" height={220}>
            <AreaChart data={yieldTrend} margin={{ left: -18, right: 6, top: 6 }}>
              <defs>
                <linearGradient id="g1" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#10b981" stopOpacity={0.5} />
                  <stop offset="100%" stopColor="#10b981" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid stroke={grid} vertical={false} />
              <XAxis dataKey="season" stroke={axis} fontSize={12} tickLine={false} axisLine={false} />
              <YAxis stroke={axis} fontSize={12} tickLine={false} axisLine={false} />
              <Tooltip contentStyle={tip} />
              <Area type="monotone" dataKey="yield" stroke="#10b981" strokeWidth={2.5} fill="url(#g1)" />
            </AreaChart>
          </ResponsiveContainer>
        </Card>

        <Card delay={0.05}>
          <CardTitle>Rainfall Forecast (mm)</CardTitle>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={rainfallForecast} margin={{ left: -18, right: 6, top: 6 }}>
              <CartesianGrid stroke={grid} vertical={false} />
              <XAxis dataKey="day" stroke={axis} fontSize={12} tickLine={false} axisLine={false} />
              <YAxis stroke={axis} fontSize={12} tickLine={false} axisLine={false} />
              <Tooltip contentStyle={tip} cursor={{ fill: "rgba(56,189,248,0.08)" }} />
              <Bar dataKey="rain" fill="#38bdf8" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </Card>

        <Card delay={0.08}>
          <CardTitle>Market Price Trend (₹/ton)</CardTitle>
          <ResponsiveContainer width="100%" height={220}>
            <LineChart data={marketPriceTrend} margin={{ left: -4, right: 6, top: 6 }}>
              <CartesianGrid stroke={grid} vertical={false} />
              <XAxis dataKey="month" stroke={axis} fontSize={12} tickLine={false} axisLine={false} />
              <YAxis stroke={axis} fontSize={12} tickLine={false} axisLine={false} domain={["dataMin-500", "dataMax+500"]} />
              <Tooltip contentStyle={tip} />
              <Line type="monotone" dataKey="price" stroke="#f59e0b" strokeWidth={2.5} dot={{ r: 3 }} />
            </LineChart>
          </ResponsiveContainer>
        </Card>

        <Card delay={0.11}>
          <CardTitle>Water Consumption (mm)</CardTitle>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={waterConsumption} margin={{ left: -18, right: 6, top: 6 }}>
              <CartesianGrid stroke={grid} vertical={false} />
              <XAxis dataKey="week" stroke={axis} fontSize={12} tickLine={false} axisLine={false} />
              <YAxis stroke={axis} fontSize={12} tickLine={false} axisLine={false} />
              <Tooltip contentStyle={tip} cursor={{ fill: "rgba(16,185,129,0.08)" }} />
              <Bar dataKey="used" stackId="a" fill="#0ea5e9" radius={[0, 0, 0, 0]} />
              <Bar dataKey="saved" stackId="a" fill="#10b981" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </Card>
      </div>

      {/* Recent activities */}
      <Card delay={0.12}>
        <CardTitle right={<Badge tone="ok">live</Badge>}>Recent Activity</CardTitle>
        <div className="divide-y divide-slate-200/60 dark:divide-white/5">
          {recentActivities.map((a, i) => (
            <div key={i} className="flex items-center gap-3 py-3">
              <div className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-black/5 text-lg dark:bg-white/5">{a.icon}</div>
              <div className="min-w-0 flex-1">
                <div className="truncate text-sm font-semibold text-slate-800 dark:text-white">{a.title}</div>
                <div className="truncate text-xs text-slate-500 dark:text-slate-400">{a.detail}</div>
              </div>
              <Badge tone={a.tone}>{a.time}</Badge>
            </div>
          ))}
        </div>
      </Card>

      <div className="flex flex-wrap gap-3 text-xs text-slate-400">
        <span className="inline-flex items-center gap-1"><Sprout className="h-3.5 w-3.5" /> 13 modules</span>
        <span className="inline-flex items-center gap-1"><Droplets className="h-3.5 w-3.5" /> FAO-56 irrigation</span>
        <span>Crop RF 99.5% · Disease 96.5% · Yield R² 0.97</span>
      </div>
    </div>
  );
}
