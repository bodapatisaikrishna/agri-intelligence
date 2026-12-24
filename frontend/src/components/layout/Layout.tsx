import { useState } from "react";
import { Outlet } from "react-router-dom";
import { MapPin } from "lucide-react";
import { useTheme } from "../../lib/theme";
import { useLang } from "../../lib/i18n";
import { useFarmSetup } from "../../lib/farm";
import { FarmSetup } from "../FarmSetup";
import { Button, Card, ErrorState, Skeleton } from "../ui";
import { Sidebar } from "./Sidebar";
import { Topbar } from "./Topbar";

export function Layout() {
  const [open, setOpen] = useState(false);
  const [editing, setEditing] = useState(false);
  const { theme } = useTheme();
  return (
    <>
      <div className={`app-bg ${theme}`} />
      <div className="mx-auto flex max-w-[1400px] gap-6 px-4 py-5 sm:px-6">
        <Sidebar open={open} onClose={() => setOpen(false)} />
        <main className="min-w-0 flex-1">
          <Topbar onMenu={() => setOpen(true)} />
          <Body editing={editing} setEditing={setEditing} />
        </main>
      </div>
    </>
  );
}

function Body({ editing, setEditing }: { editing: boolean; setEditing: (v: boolean) => void }) {
  const { t } = useLang();
  const { farm, reference } = useFarmSetup();

  if (reference.error) {
    return (
      <Card>
        <ErrorState>{t("Could not connect. Check your internet and try again.")}</ErrorState>
        <div className="mt-3"><Button onClick={reference.reload}>{t("Try again")}</Button></div>
      </Card>
    );
  }
  if (!reference.data) return <Card><Skeleton className="h-40 w-full" /></Card>;
  if (!farm || editing) return <FarmSetup reference={reference.data} onDone={() => setEditing(false)} />;

  const crop = reference.data.crops.find((c) => c.id === farm.crop);
  return (
    <>
      <div className="mb-5 flex items-center gap-2 text-sm text-slate-600 dark:text-slate-300">
        <MapPin className="h-4 w-4 shrink-0 text-brand-500" />
        <span className="min-w-0 truncate">
          {farm.district}, {farm.state} · {t(crop?.name ?? farm.crop)} · {t("{n} acres", { n: farm.acres })}
        </span>
        <button onClick={() => setEditing(true)} className="shrink-0 px-2 py-1 font-semibold text-brand-600 underline dark:text-brand-300">
          {t("Change")}
        </button>
      </div>
      <Outlet key={JSON.stringify(farm)} />
    </>
  );
}
