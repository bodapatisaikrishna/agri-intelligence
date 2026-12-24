import { useRef, useState } from "react";
import { Microscope, Upload, Camera } from "lucide-react";
import { Card, CardTitle, PageHeader, Button, Placeholder, ErrorState, Skeleton, Badge } from "../components/ui";
import { api } from "../lib/api";
import { useAction } from "../lib/useAction";
import { useLang } from "../lib/i18n";

export default function DiseaseDiagnosis() {
  const { t: tr } = useLang();
  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const camRef = useRef<HTMLInputElement>(null);
  const { data, loading, error, run } = useAction((f: File) => api.upload("/predict-disease", f, { top_k: 3 }));

  function choose(f?: File | null) {
    if (!f) return;
    setFile(f);
    setPreviewUrl(URL.createObjectURL(f));
  }

  const t = data?.treatment ?? {};
  const heat = data?.explanation?.heatmap_png_base64;

  // Below this the model is guessing, so no disease or medicine is shown.
  const sure = (data?.top_prediction.confidence ?? 0) >= 0.6;

  return (
    <div>
      <PageHeader icon={<Microscope className="h-6 w-6 text-brand-500" />} title={tr("Leaf disease")}
        subtitle={tr("Take a clear photo of one sick leaf.")} />
      <div className="mb-5 rounded-xl border border-amber-500/40 bg-amber-500/10 px-4 py-3 text-sm text-amber-800 dark:text-amber-200">
        {tr("This works only for tomato, potato, maize, grape and apple leaves. For paddy, wheat, cotton or any other crop the answer will be wrong. Ask your Krishi Vigyan Kendra.")}
      </div>
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-[0.9fr_1.1fr]">
        <Card>
          <CardTitle>{tr("Leaf photo")}</CardTitle>
          <div
            onClick={() => inputRef.current?.click()}
            onDragOver={(e) => e.preventDefault()}
            onDrop={(e) => { e.preventDefault(); choose(e.dataTransfer.files?.[0]); }}
            className="cursor-pointer rounded-2xl border-2 border-dashed border-slate-300 bg-white/30 p-8 text-center text-sm text-slate-500 transition hover:border-brand-500 hover:bg-brand-500/5 dark:border-white/15 dark:bg-white/[0.02] dark:text-slate-400"
          >
            <Upload className="mx-auto mb-2 h-7 w-7 text-brand-500" />
            {file ? file.name : tr("Choose a leaf photo")}
          </div>
          <input ref={inputRef} type="file" accept="image/*" hidden onChange={(e) => choose(e.target.files?.[0])} />
          <input ref={camRef} type="file" accept="image/*" capture="environment" hidden onChange={(e) => choose(e.target.files?.[0])} />

          <div className="mt-3 grid grid-cols-2 gap-2">
            <button onClick={() => camRef.current?.click()}
              className="flex items-center justify-center gap-2 rounded-xl bg-white/60 py-2.5 text-sm font-semibold text-slate-700 ring-1 ring-slate-200 hover:bg-white dark:bg-white/5 dark:text-slate-200 dark:ring-white/10">
              <Camera className="h-4 w-4" /> {tr("Camera")}
            </button>
            <Button onClick={() => file && run(file)} disabled={!file || loading}>{loading ? tr("Please wait…") : tr("Check leaf")}</Button>
          </div>

          {previewUrl && <img src={previewUrl} alt="leaf" className="mt-4 max-h-64 w-full rounded-xl object-cover" />}
        </Card>

        <Card delay={0.05}>
          <CardTitle>{tr("Result")}</CardTitle>
          {loading && <div className="space-y-3"><Skeleton className="h-24 w-full" /><Skeleton className="h-40 w-full" /></div>}
          {error && <ErrorState>{error}</ErrorState>}
          {!loading && !error && !data && <Placeholder>{tr("Add a leaf photo to see the result.")}</Placeholder>}
          {data && !sure && (
            <Placeholder>{tr("The computer is not sure about this photo. Take a clear, close photo of one leaf in daylight, or show the leaf to your Krishi Vigyan Kendra.")}</Placeholder>
          )}
          {data && sure && (
            <div className="space-y-3">
              <div className="rounded-2xl border border-slate-200/60 bg-white/40 p-4 dark:border-white/10 dark:bg-white/[0.03]">
                <div className="flex items-baseline justify-between">
                  <span className="font-display text-lg font-bold text-slate-800 dark:text-white">{data.top_prediction.label}</span>
                  <span className="font-bold text-brand-500">{(data.top_prediction.confidence * 100).toFixed(1)}%</span>
                </div>
                <div className="mt-3 text-xs text-slate-500 dark:text-slate-400">{tr("Leaf area affected (rough)")}: {data.severity.estimated_percent}%</div>
                <div className="mt-1 h-3 overflow-hidden rounded-full bg-black/10 dark:bg-black/30">
                  <div className="h-full rounded-full bg-gradient-to-r from-lime-400 via-amber-400 to-rose-500" style={{ width: data.severity.estimated_percent + "%" }} />
                </div>
                {t.chemical ? (
                  <div className="mt-4 space-y-1 text-sm leading-relaxed">
                    <div><span className="font-semibold text-brand-500">{tr("Cause")}:</span> {t.pathogen || "-"}</div>
                    <div><span className="font-semibold text-brand-500">{tr("Medicine")}:</span> {t.chemical}</div>
                    <div><span className="font-semibold text-brand-500">{tr("Organic")}:</span> {t.organic}</div>
                    <div><span className="font-semibold text-brand-500">{tr("Cost, rough")}:</span> ~{t.est_cost_per_acre} {t.currency || ""}/acre</div>
                    <div className="pt-1 text-xs">{tr("Show the leaf to your agriculture officer before buying medicine, and follow the dose on the label.")}</div>
                  </div>
                ) : (
                  <div className="mt-3 text-sm font-medium text-brand-500">{t.message || "Healthy."}</div>
                )}
              </div>
              {heat && (
                <div className="rounded-2xl border border-slate-200/60 bg-white/40 p-4 dark:border-white/10 dark:bg-white/[0.03]">
                  <div className="mb-2 flex items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
                    <Badge tone="info">{tr("Where the computer looked")}</Badge>
                  </div>
                  <img src={`data:image/png;base64,${heat}`} alt="grad-cam" className="w-full rounded-xl" />
                </div>
              )}
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
