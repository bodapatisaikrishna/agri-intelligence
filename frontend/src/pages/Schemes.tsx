import { useState } from "react";
import { Landmark, ExternalLink, CheckCircle2 } from "lucide-react";
import { Card, CardTitle, PageHeader, Button, Field, Placeholder, ErrorState, Skeleton, Badge } from "../components/ui";
import { api } from "../lib/api";
import { useAction } from "../lib/useAction";

const TOGGLES: [string, string][] = [
  ["wants_insurance", "Want crop insurance"], ["wants_irrigation", "Planning irrigation"],
  ["wants_organic", "Interested in organic"], ["has_kcc", "Already have KCC"], ["is_income_tax_payer", "Income-tax payer"],
];

export default function Schemes() {
  const [form, setForm] = useState<any>({ landholding_ha: 0.8, crop: "rice", wants_insurance: false, wants_irrigation: false, wants_organic: false, has_kcc: false, is_income_tax_payer: false });
  const { data, loading, error, run } = useAction((b) => api.post("/eligible-schemes", b));
  const set = (k: string, v: any) => setForm((f: any) => ({ ...f, [k]: v }));

  return (
    <div>
      <PageHeader icon={<Landmark className="h-6 w-6 text-brand-500" />} title="Government Schemes"
        subtitle="Schemes you likely qualify for, with reasons and official links." />
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-[0.8fr_1.2fr]">
        <Card>
          <CardTitle>Farmer Profile</CardTitle>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Landholding (ha)" type="number" step="any" value={form.landholding_ha} onChange={(e) => set("landholding_ha", parseFloat(e.target.value))} />
            <Field label="Crop" value={form.crop} onChange={(e) => set("crop", e.target.value)} />
          </div>
          <div className="mt-4 space-y-2">
            {TOGGLES.map(([k, label]) => (
              <label key={k} className="flex cursor-pointer items-center gap-2 text-sm text-slate-600 dark:text-slate-300">
                <input type="checkbox" checked={form[k]} onChange={(e) => set(k, e.target.checked)} className="h-4 w-4 accent-brand-500" />
                {label}
              </label>
            ))}
          </div>
          <div className="mt-4"><Button onClick={() => run(form)} disabled={loading}>{loading ? "Checking…" : "Find Eligible Schemes"}</Button></div>
        </Card>

        <Card delay={0.05}>
          <CardTitle right={data ? <Badge tone="ok">{data.eligible_count} matched</Badge> : undefined}>Eligible Schemes</CardTitle>
          {loading && <div className="space-y-3">{[0, 1, 2].map((i) => <Skeleton key={i} className="h-20 w-full" />)}</div>}
          {error && <ErrorState>{error}</ErrorState>}
          {!loading && !error && !data && <Placeholder>Enter your profile to find schemes.</Placeholder>}
          {data && (
            <div className="space-y-3">
              <div className="text-sm text-slate-500 dark:text-slate-400">Category: <span className="font-semibold capitalize text-slate-700 dark:text-white">{data.profile.category}</span></div>
              {data.eligible_schemes.map((s: any) => (
                <div key={s.id} className="rounded-2xl border border-slate-200/60 bg-white/40 p-4 dark:border-white/10 dark:bg-white/[0.03]">
                  <a href={s.url} target="_blank" rel="noopener" className="inline-flex items-center gap-1 font-semibold text-brand-600 hover:underline dark:text-brand-300">
                    {s.name} <ExternalLink className="h-3.5 w-3.5" />
                  </a>
                  <div className="mt-1 text-sm text-slate-600 dark:text-slate-300">{s.benefit}</div>
                  <div className="mt-2 flex items-start gap-1.5 text-xs text-slate-500 dark:text-slate-400">
                    <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-brand-500" />{s.why_eligible} · {s.how_to_apply}
                  </div>
                </div>
              ))}
              <p className="text-[11px] italic text-slate-400">{data.disclaimer}</p>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
