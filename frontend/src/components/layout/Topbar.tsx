import { Sun, Moon, Menu } from "lucide-react";
import { useTheme } from "../../lib/theme";
import { LANGUAGES, useLang, type Lang } from "../../lib/i18n";

export function Topbar({ onMenu }: { onMenu: () => void }) {
  const { theme, toggle } = useTheme();
  const { lang, setLang, t } = useLang();
  return (
    <header className="glass mb-5 flex items-center gap-3 px-4 py-3">
      <button onClick={onMenu} aria-label={t("Menu")}
        className="flex items-center gap-2 rounded-lg p-2 text-sm font-semibold text-slate-600 hover:bg-black/5 dark:text-slate-300 dark:hover:bg-white/5 lg:hidden">
        <Menu className="h-5 w-5" /> {t("Menu")}
      </button>
      <div className="flex-1" />
      <select aria-label="Language / भाषा / భాష" value={lang} onChange={(e) => setLang(e.target.value as Lang)}
        className="rounded-xl border border-slate-300 bg-white/60 px-3 py-2 text-sm font-semibold text-slate-700 outline-none focus:border-brand-500 dark:border-white/10 dark:bg-[#121a16] dark:text-slate-200">
        {LANGUAGES.map(([code, label]) => <option key={code} value={code}>{label}</option>)}
      </select>
      <button onClick={toggle} aria-label={t("Light or dark screen")}
        className="rounded-xl p-2 text-slate-500 transition hover:bg-black/5 hover:text-slate-800 dark:text-slate-400 dark:hover:bg-white/5 dark:hover:text-white">
        {theme === "dark" ? <Sun className="h-5 w-5" /> : <Moon className="h-5 w-5" />}
      </button>
    </header>
  );
}
