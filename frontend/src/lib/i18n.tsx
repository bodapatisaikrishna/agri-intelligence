import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { TRANSLATIONS } from "./translations";

export type Lang = "en" | "hi" | "te";
export const LANGUAGES: [Lang, string][] = [["en", "English"], ["hi", "हिन्दी"], ["te", "తెలుగు"]];

// Technical phrases from the API, in plain English.
const PLAIN: Record<string, string> = {
  "50% N basal": "Half the nitrogen at sowing or planting",
  "25% N at tillering": "One quarter of the nitrogen when side shoots appear",
  "25% N at panicle initiation": "One quarter of the nitrogen when ears start to form",
  "1/3 N basal": "One third of the nitrogen at sowing",
  "1/3 N at knee-high": "One third of the nitrogen when plants are knee-high",
  "1/3 N at tasseling": "One third of the nitrogen when tassels appear",
  "50% N at first irrigation (CRI stage)": "Half the nitrogen at the first watering (about 21 days)",
  "basal P,K + 1/3 N": "All phosphorus and potash, and one third of the nitrogen, at sowing",
  "1/3 N at squaring": "One third of the nitrogen when flower buds form",
  "1/3 N at flowering": "One third of the nitrogen at flowering",
  "full basal": "The full amount at sowing",
  "full N,P,K basal (legume fixes most N)": "The full amount at sowing",
  "Rainfed, no N": "Rain only, no nitrogen",
  "Rainfed + 100N": "Rain only, with nitrogen",
  "Deficit irrig + 100N": "Some watering, with nitrogen",
  "Full irrig + 120N": "Full watering, with nitrogen",
};

type Vars = Record<string, string | number>;
interface LangCtx {
  lang: Lang;
  setLang: (l: Lang) => void;
  /** Translate an English sentence. Unknown sentences stay in English. */
  t: (text: string, vars?: Vars) => string;
  /** "2026-12-24" -> "24 Dec" in the chosen language. */
  day: (iso: string) => string;
}

const Ctx = createContext<LangCtx | null>(null);

function initial(): Lang {
  const saved = localStorage.getItem("agri-lang");
  const wanted = saved ?? navigator.language.slice(0, 2);
  return wanted === "hi" || wanted === "te" ? wanted : "en";
}

export function LangProvider({ children }: { children: ReactNode }) {
  const [lang, setLang] = useState<Lang>(initial);

  useEffect(() => {
    document.documentElement.lang = lang;
    localStorage.setItem("agri-lang", lang);
  }, [lang]);

  const t = (text: string, vars: Vars = {}) => {
    const row = TRANSLATIONS[text];
    const found = lang === "en" ? PLAIN[text] ?? text : row?.[lang === "hi" ? 0 : 1] ?? text;
    return found.replace(/\{(\w+)\}/g, (whole, name) => String(vars[name] ?? whole));
  };
  const day = (iso: string) =>
    new Date(iso + "T00:00:00").toLocaleDateString(`${lang}-IN`, { day: "numeric", month: "short" });

  return <Ctx.Provider value={{ lang, setLang, t, day }}>{children}</Ctx.Provider>;
}

export function useLang() {
  const ctx = useContext(Ctx);
  if (!ctx) throw new Error("useLang needs LangProvider");
  return ctx;
}
