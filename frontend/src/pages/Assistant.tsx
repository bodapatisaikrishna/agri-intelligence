import { useRef, useState } from "react";
import { MessagesSquare, Send, Mic, Wrench } from "lucide-react";
import { motion } from "framer-motion";
import { Card, PageHeader } from "../components/ui";
import { api } from "../lib/api";
import { useLang } from "../lib/i18n";
import { useFarm } from "../lib/farm";

interface Msg { role: "user" | "assistant"; text: string; tool?: string | null }
const SUGGESTIONS = [
  "What is today's mandi price for my crop?",
  "Which government schemes can I get?",
  "How much fertilizer does my crop need?",
  "Will it rain this week?",
];

// Speech typing is built into Chrome and Safari; other browsers have no button.
const Speech = (window as any).SpeechRecognition ?? (window as any).webkitSpeechRecognition;

export default function Assistant() {
  const { t, lang } = useLang();
  const { farm } = useFarm();
  const [listening, setListening] = useState(false);
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);

  async function send(text: string) {
    const q = text.trim();
    if (!q || busy) return;
    const history = msgs.map((m) => ({ role: m.role, content: m.text }));
    setMsgs((m) => [...m, { role: "user", text: q }]);
    setInput("");
    setBusy(true);
    try {
      const d = await api.post("/assistant", { message: q, history, farm });
      setMsgs((m) => [...m, { role: "assistant", text: d.reply, tool: d.tool_used }]);
    } catch {
      setMsgs((m) => [...m, { role: "assistant", text: "⚠️ " + t("The assistant is not available now. Please try again later.") }]);
    } finally {
      setBusy(false);
      setTimeout(() => scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" }), 50);
    }
  }

  function listen() {
    const rec = new Speech();
    rec.lang = `${lang}-IN`;
    rec.onresult = (e: any) => setInput(e.results[0][0].transcript);
    rec.onend = () => setListening(false);
    rec.onerror = () => setListening(false);
    setListening(true);
    rec.start();
  }

  return (
    <div>
      <PageHeader icon={<MessagesSquare className="h-6 w-6 text-brand-500" />} title={t("Ask a question")}
        subtitle={t("Ask in any language. Your question and farm details are sent to an outside AI service (NVIDIA).")} />
      <Card className="flex h-[64vh] flex-col">
        <div ref={scrollRef} className="flex-1 space-y-3 overflow-y-auto pr-1">
          {msgs.length === 0 && (
            <div className="flex h-full flex-col items-center justify-center text-center">
              <div className="grid h-14 w-14 place-items-center rounded-2xl bg-brand-500/15 text-brand-500"><MessagesSquare className="h-7 w-7" /></div>
              <p className="mt-3 max-w-sm text-sm text-slate-500 dark:text-slate-400">{t("Ask about prices, weather, crops or schemes. Try one:")}</p>
              <div className="mt-4 flex flex-wrap justify-center gap-2">
                {SUGGESTIONS.map((s) => (
                  <button key={s} onClick={() => send(t(s))} className="rounded-full bg-black/5 px-3 py-1.5 text-xs font-medium text-slate-600 ring-1 ring-slate-200 hover:bg-brand-500/10 hover:text-brand-600 dark:bg-white/5 dark:text-slate-300 dark:ring-white/10">{t(s)}</button>
                ))}
              </div>
            </div>
          )}
          {msgs.map((m, i) => (
            <motion.div key={i} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }}
              className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
              <div className={`max-w-[85%] whitespace-pre-wrap rounded-2xl px-3.5 py-2.5 text-sm ${m.role === "user"
                ? "bg-gradient-to-br from-brand-400 to-brand-500 text-emerald-950"
                : "bg-black/5 text-slate-700 dark:bg-white/5 dark:text-slate-200"}`}>
                {m.text}
                {m.tool && <div className="mt-1 flex items-center gap-1 text-[10px] opacity-70"><Wrench className="h-3 w-3" /> {t("Checked with app data")}</div>}
              </div>
            </motion.div>
          ))}
          {busy && <div className="text-xs text-slate-400">{t("Please wait…")}</div>}
        </div>

        <div className="mt-3 flex items-center gap-2 border-t border-slate-200/50 pt-3 dark:border-white/10">
          <input value={input} onChange={(e) => setInput(e.target.value)} onKeyDown={(e) => e.key === "Enter" && send(input)}
            placeholder={listening ? t("Listening…") : t("Type or speak your question")} className="field-input flex-1" />
          {Speech && (
            <button onClick={listen} disabled={listening} aria-label={t("Speak")} title={t("Speak")}
              className={`grid h-11 w-11 shrink-0 place-items-center rounded-xl ${listening ? "animate-pulse bg-rose-500/20 text-rose-600" : "bg-black/5 text-slate-600 dark:bg-white/5 dark:text-slate-300"}`}><Mic className="h-5 w-5" /></button>
          )}
          <button onClick={() => send(input)} disabled={busy} aria-label={t("Send")} className="grid h-11 w-11 shrink-0 place-items-center rounded-xl bg-gradient-to-br from-brand-400 to-brand-500 text-emerald-950 shadow-glow disabled:opacity-50"><Send className="h-4 w-4" /></button>
        </div>
        <p className="mt-2 text-[11px] italic text-slate-400">{t("Answers come from an AI and can be wrong. Check with your Krishi Vigyan Kendra before spending money.")}</p>
      </Card>
    </div>
  );
}
