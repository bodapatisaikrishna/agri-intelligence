import { useRef, useState } from "react";
import { Microscope, Upload, Camera } from "lucide-react";
import { Card, CardTitle, PageHeader, Button, Placeholder, ErrorState, Skeleton, Badge } from "../components/ui";
import { api } from "../lib/api";
import { useAction } from "../lib/useAction";

export default function DiseaseDiagnosis() {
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

  return (
    <div>
      <PageHeader icon={<Microscope className="h-6 w-6 text-brand-500" />} title="Leaf Disease Diagnosis"
        subtitle="Upload a leaf photo for an AI diagnosis, severity estimate, Grad-CAM and treatment plan." />
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-[0.9fr_1.1fr]">
        <Card>
          <CardTitle>Leaf Image</CardTitle>
          <div
            onClick={() => inputRef.current?.click()}
            onDragOver={(e) => e.preventDefault()}
            onDrop={(e) => { e.preventDefault(); choose(e.dataTransfer.files?.[0]); }}
            className="cursor-pointer rounded-2xl border-2 border-dashed border-slate-300 bg-white/30 p-8 text-center text-sm text-slate-500 transition hover:border-brand-500 hover:bg-brand-500/5 dark:border-white/15 dark:bg-white/[0.02] dark:text-slate-400"
          >
            <Upload className="mx-auto mb-2 h-7 w-7 text-brand-500" />
            {file ? file.name : "Drag & drop a leaf photo, or click to browse"}
          </div>
          <input ref={inputRef} type="file" accept="image/*" hidden onChange={(e) => choose(e.target.files?.[0])} />
          <input ref={camRef} type="file" accept="image/*" capture="environment" hidden onChange={(e) => choose(e.target.files?.[0])} />

          <div className="mt-3 grid grid-cols-2 gap-2">
            <button onClick={() => camRef.current?.click()}
              className="flex items-center justify-center gap-2 rounded-xl bg-white/60 py-2.5 text-sm font-semibold text-slate-700 ring-1 ring-slate-200 hover:bg-white dark:bg-white/5 dark:text-slate-200 dark:ring-white/10">
              <Camera className="h-4 w-4" /> Camera
            </button>
            <Button onClick={() => file && run(file)} disabled={!file || loading}>{loading ? "Analysing…" : "Diagnose"}</Button>
          </div>

          {previewUrl && <img src={previewUrl} alt="leaf" className="mt-4 max-h-64 w-full rounded-xl object-cover" />}
        </Card>

        <Card delay={0.05}>
          <CardTitle>Diagnosis</CardTitle>
          {loading && <div className="space-y-3"><Skeleton className="h-24 w-full" /><Skeleton className="h-40 w-full" /></div>}
          {error && <ErrorState>{error}</ErrorState>}
          {!loading && !error && !data && <Placeholder>Upload a leaf image to diagnose.</Placeholder>}
          {data && (
            <div className="space-y-3">
              <div className="rounded-2xl border border-slate-200/60 bg-white/40 p-4 dark:border-white/10 dark:bg-white/[0.03]">
                <div className="flex items-baseline justify-between">
                  <span className="font-display text-lg font-bold text-slate-800 dark:text-white">{data.top_prediction.label}</span>
                  <span className="font-bold text-brand-500">{(data.top_prediction.confidence * 100).toFixed(1)}%</span>
                </div>
                <div className="mt-3 text-xs text-slate-500 dark:text-slate-400">Severity (approx.): {data.severity.estimated_percent}%</div>
                <div className="mt-1 h-3 overflow-hidden rounded-full bg-black/10 dark:bg-black/30">
                  <div className="h-full rounded-full bg-gradient-to-r from-lime-400 via-amber-400 to-rose-500" style={{ width: data.severity.estimated_percent + "%" }} />
                </div>
                {t.chemical ? (
                  <div className="mt-4 space-y-1 text-sm leading-relaxed">
                    <div><span className="font-semibold text-brand-500">Pathogen:</span> {t.pathogen || "-"}</div>
                    <div><span className="font-semibold text-brand-500">Chemical:</span> {t.chemical}</div>
                    <div><span className="font-semibold text-brand-500">Organic:</span> {t.organic}</div>
                    <div><span className="font-semibold text-brand-500">Est. cost:</span> ~{t.est_cost_per_acre} {t.currency || ""}/acre</div>
                  </div>
                ) : (
                  <div className="mt-3 text-sm font-medium text-brand-500">{t.message || "Healthy."}</div>
                )}
              </div>
              {heat && (
                <div className="rounded-2xl border border-slate-200/60 bg-white/40 p-4 dark:border-white/10 dark:bg-white/[0.03]">
                  <div className="mb-2 flex items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
                    Grad-CAM <Badge tone="info">where the model looked</Badge>
                  </div>
                  <img src={`data:image/png;base64,${heat}`} alt="grad-cam" className="w-full rounded-xl" />
                </div>
              )}
              {data.disclaimer && <p className="text-[11px] italic text-slate-400">{data.disclaimer}</p>}
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
