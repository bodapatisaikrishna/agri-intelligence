import { useState } from "react";
import { MapPin } from "lucide-react";
import { Button, Card, Field, SelectField } from "./ui";
import { useLang, LANGUAGES } from "../lib/i18n";
import { useFarmSetup, type Reference } from "../lib/farm";

export function FarmSetup({ reference, onDone }: { reference: Reference; onDone: () => void }) {
  const { t, lang, setLang } = useLang();
  const { farm, setFarm } = useFarmSetup();
  const [state, setState] = useState(farm?.state ?? "");
  const [district, setDistrict] = useState(farm?.district ?? "");
  const [crop, setCrop] = useState(farm?.crop ?? "");
  const [acres, setAcres] = useState(farm ? String(farm.acres) : "");

  const place = reference.states[state]?.find((d) => d.name === district);
  const size = parseFloat(acres);
  const ready = place && crop && size > 0 && size <= 100000;

  return (
    <div className="mx-auto max-w-lg">
      <Card>
        <div className="mb-4 flex gap-2">
          {LANGUAGES.map(([code, label]) => (
            <button key={code} type="button" onClick={() => setLang(code)} aria-pressed={lang === code}
              className={`flex-1 rounded-xl px-3 py-2.5 text-sm font-semibold ring-1 transition ${lang === code
                ? "bg-brand-500/20 text-brand-700 ring-brand-500/40 dark:text-brand-300"
                : "bg-black/5 text-slate-600 ring-transparent dark:bg-white/5 dark:text-slate-300"}`}>
              {label}
            </button>
          ))}
        </div>
        <h1 className="flex items-center gap-2 font-display text-xl font-extrabold text-slate-800 dark:text-white">
          <MapPin className="h-5 w-5 text-brand-500" /> {t("Tell us about your farm")}
        </h1>
        <p className="mb-4 mt-1 text-sm text-slate-500 dark:text-slate-400">
          {t("We use this to show your mandi prices, weather and schemes. It is saved only on this phone.")}
        </p>
        <form className="space-y-3" onSubmit={(e) => {
          e.preventDefault();
          if (!place || !ready) return;
          setFarm({ state, district, lat: place.lat, lon: place.lon, crop, acres: size });
          onDone();
        }}>
          <SelectField label={t("State")} value={state} onChange={(e) => { setState(e.target.value); setDistrict(""); }}>
            <option value="">{t("Choose")}</option>
            {Object.keys(reference.states).map((s) => <option key={s}>{s}</option>)}
          </SelectField>
          <SelectField label={t("District")} value={district} disabled={!state} onChange={(e) => setDistrict(e.target.value)}>
            <option value="">{t("Choose")}</option>
            {(reference.states[state] ?? []).map((d) => <option key={d.name}>{d.name}</option>)}
          </SelectField>
          <SelectField label={t("Main crop")} value={crop} onChange={(e) => setCrop(e.target.value)}>
            <option value="">{t("Choose")}</option>
            {reference.crops.map((c) => <option key={c.id} value={c.id}>{t(c.name)}</option>)}
          </SelectField>
          <Field label={t("Land (acres)")} type="number" inputMode="decimal" min={0.01} step="any" value={acres}
            onChange={(e) => setAcres(e.target.value)} />
          <Button type="submit" disabled={!ready}>{t("Save")}</Button>
        </form>
      </Card>
    </div>
  );
}
