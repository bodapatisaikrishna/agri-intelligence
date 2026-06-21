import { useRef, useState } from "react";
import { MessagesSquare, Send, Mic, Wrench } from "lucide-react";
import { motion } from "framer-motion";
import { Card, PageHeader } from "../components/ui";
import { api } from "../lib/api";

interface Msg { role: "user" | "assistant"; text: string; tool?: string | null }
const SUGGESTIONS = [
  "How do I treat tomato late blight?",
  "Best time to sell wheat?",
  "How much fertilizer for 2 ha of rice?",
  "వరికి ఎంత నీరు అవసరం?",
];

export default function Assistant() {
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
      const d = await api.post("/assistant", { message: q, history });
      setMsgs((m) => [...m, { role: "assistant", text: d.reply, tool: d.tool_used }]);
    } catch (e: any) {
      setMsgs((m) => [...m, { role: "assistant", text: "⚠️ " + (e?.message ?? String(e)) }]);
    } finally {
      setBusy(false);
      setTimeout(() => scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: "smooth" }), 50);
    }
  }

  return (
    <div>
      <PageHeader icon={<MessagesSquare className="h-6 w-6 text-brand-500" />} title="AI Assistant"
        subtitle="Ask in any language — it can call the platform's models to ground answers." />
      <Card className="flex h-[64vh] flex-col">
        <div ref={scrollRef} className="flex-1 space-y-3 overflow-y-auto pr-1">
          {msgs.length === 0 && (
            <div className="flex h-full flex-col items-center justify-center text-center">
              <div className="grid h-14 w-14 place-items-center rounded-2xl bg-brand-500/15 text-brand-500"><MessagesSquare className="h-7 w-7" /></div>
              <p className="mt-3 max-w-sm text-sm text-slate-500 dark:text-slate-400">Ask about crops, disease, weather, prices or schemes. Try one:</p>
              <div className="mt-4 flex flex-wrap justify-center gap-2">
                {SUGGESTIONS.map((s) => (
                  <button key={s} onClick={() => send(s)} className="rounded-full bg-black/5 px-3 py-1.5 text-xs font-medium text-slate-600 ring-1 ring-slate-200 hover:bg-brand-500/10 hover:text-brand-600 dark:bg-white/5 dark:text-slate-300 dark:ring-white/10">{s}</button>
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
                {m.tool && <div className="mt-1 flex items-center gap-1 text-[10px] opacity-70"><Wrench className="h-3 w-3" /> used {m.tool}</div>}
              </div>
            </motion.div>
          ))}
          {busy && <div className="text-xs text-slate-400">Thinking… (free-tier LLM can be slow)</div>}
        </div>

        <div className="mt-3 flex items-center gap-2 border-t border-slate-200/50 pt-3 dark:border-white/10">
          <input value={input} onChange={(e) => setInput(e.target.value)} onKeyDown={(e) => e.key === "Enter" && send(input)}
            placeholder="Ask anything about your farm…" className="field-input flex-1" />
          <button title="Voice input (coming soon)" className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-black/5 text-slate-500 hover:bg-white/10 dark:bg-white/5"><Mic className="h-4 w-4" /></button>
          <button onClick={() => send(input)} disabled={busy} className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-gradient-to-br from-brand-400 to-brand-500 text-emerald-950 shadow-glow disabled:opacity-50"><Send className="h-4 w-4" /></button>
        </div>
        <p className="mt-2 text-[11px] italic text-slate-400">Uses an external LLM (NVIDIA_API_KEY). Free-tier endpoint may be slow/rate-limited.</p>
      </Card>
    </div>
  );
}
