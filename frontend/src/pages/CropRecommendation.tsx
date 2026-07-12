import { useState } from "react";
import { Sprout } from "lucide-react";
import { Card, CardTitle, PageHeader, Button, Field, MetricBar, Placeholder, ErrorState, Skeleton, Badge } from "../components/ui";
import { api } from "../lib/api";
import { useAction } from "../lib/useAction";

const PRESETS: Record<string, any> = {
  rice: { N: 90, P: 42, K: 43, temperature: 20.9, humidity: 82, ph: 6.5, rainfall: 202.9 },
  apple: { N: 20, P: 130, K: 200, temperature: 22, humidity: 92, ph: 5.9, rainfall: 110 },
};
const FIELDS: [string, string][] = [
  ["N", "Nitrogen (N)"], ["P", "Phosphorus (P)"], ["K", "Potassium (K)"], ["ph", "Soil pH"],
  ["temperature", "Temperature (°C)"], ["humidity", "Humidity (%)"], ["rainfall", "Rainfall (mm)"],
];

export default function CropRecommendation() {
  const [form, setForm] = useState<Record<string, number>>(PRESETS.rice);
  const { data, loading, error, run } = useAction((body) => api.post("/predict", body, { top_k: 5 }));
  const set = (k: string, v: string) => setForm((f) => ({ ...f, [k]: parseFloat(v) }));

  const recs = data?.recommendations ?? [];
  const maxAbs = Math.max(1, ...recs.flatMap((r: any) => r.explanation.top_drivers.map((d: any) => Math.abs(d.shap_value))));

  return (
    <div>
      <PageHeader icon={<Sprout className="h-6 w-6 text-brand-500" />} title="Crop Recommendation"
        subtitle="Best-suited crops for your soil and climate, with SHAP explanations." />
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-[0.9fr_1.1fr]">
        <Card>
          <CardTitle>Soil &amp; Climate</CardTitle>
          <div className="mb-3 flex gap-2">
            {Object.keys(PRESETS).map((p) => (
              <button key={p} onClick={() => setForm(PRESETS[p])}
                className="rounded-lg bg-brand-500/10 px-3 py-1.5 text-xs font-semibold capitalize text-brand-600 ring-1 ring-brand-500/20 hover:bg-brand-500/20 dark:text-brand-300">
                {p} example
              </button>
            ))}
          </div>
          <div className="grid grid-cols-2 gap-3">
            {FIELDS.map(([k, label]) => (
              <Field key={k} label={label} type="number" step="any" value={form[k]} onChange={(e) => set(k, e.target.value)} />
            ))}
          </div>
          <div className="mt-4"><Button onClick={() => run(form)} disabled={loading}>{loading ? "Predicting…" : "Recommend Crops"}</Button></div>
        </Card>

        <Card delay={0.05}>
          <CardTitle right={data ? <Badge tone="info">{data.model}</Badge> : undefined}>Recommendations</CardTitle>
          {loading && <div className="space-y-3">{[0, 1, 2].map((i) => <Skeleton key={i} className="h-20 w-full" />)}</div>}
          {error && <ErrorState>{error}</ErrorState>}
          {!loading && !error && recs.length === 0 && <Placeholder>Enter values and run to see recommendations.</Placeholder>}
          {data?.input_check && !data.input_check.reliable && (
            <div className="mb-3 rounded-xl border border-amber-500/40 bg-amber-500/10 px-3 py-2 text-xs text-amber-700 dark:text-amber-300">
              ⚠️ {data.input_check.note}
              {" "}({data.input_check.out_of_range.map((o: any) => `${o.feature}=${o.value}`).join(", ")})
            </div>
          )}
          <div className="space-y-3">
            {recs.map((rec: any) => (
              <div key={rec.rank} className="animate-fadeUp rounded-2xl border border-slate-200/60 bg-white/40 p-4 dark:border-white/10 dark:bg-white/[0.03]">
                <div className="flex items-baseline justify-between">
                  <span className="font-display text-lg font-bold capitalize text-slate-800 dark:text-white">
                    <span className="mr-1.5 text-brand-500">#{rec.rank}</span>{rec.crop}
                  </span>
                  <span className="font-bold text-brand-500">{(rec.confidence * 100).toFixed(1)}%</span>
                </div>
                <div className="mt-2">
                  {rec.explanation.top_drivers.slice(0, 5).map((d: any) => (
                    <MetricBar key={d.feature} label={d.feature} value={d.shap_value} max={maxAbs} fmt={(n) => n.toFixed(3)} />
                  ))}
                </div>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
}
