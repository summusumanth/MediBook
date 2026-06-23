import { useEffect, useRef, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Send, Stethoscope, Bot } from "lucide-react";
import { openChatSocket, sendMessage } from "../lib/ws";
import type { ChatMessage, DoctorCard, Slot } from "../types";

export function Chat({ sessionId }: { sessionId: string | null }) {
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      role: "assistant",
      kind: "text",
      text: "Hi! Tell me your symptoms or ask about a doctor — I can help you find care across AP & Telangana.",
    },
  ]);
  const [input, setInput] = useState("");
  const [connected, setConnected] = useState(false);
  const [waiting, setWaiting] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);
  const streamingRef = useRef(false);
  const endRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!sessionId) return;
    const ws = openChatSocket(sessionId, (e) => {
      if (e.type === "assistant_delta") {
        const text = String((e as any).text ?? "");
        setMessages((m) => {
          const last = m[m.length - 1];
          if (streamingRef.current && last && last.role === "assistant" && last.kind === "text") {
            return [...m.slice(0, -1), { ...last, text: last.text + text }];
          }
          streamingRef.current = true;
          return [...m, { role: "assistant", kind: "text", text }];
        });
      } else if (e.type === "hospital_options") {
        streamingRef.current = false;
        setMessages((m) => [...m, { role: "assistant", kind: "doctors", items: (e as any).items as DoctorCard[] }]);
      } else if (e.type === "slot_options") {
        streamingRef.current = false;
        setMessages((m) => [...m, { role: "assistant", kind: "slots", slots: (e as any).slots as Slot[] }]);
      } else if (e.type === "appointment_confirmed") {
        streamingRef.current = false;
        setMessages((m) => [...m, { role: "assistant", kind: "confirmed", code: String((e as any).confirmation_code ?? "") }]);
      } else if (e.type === "done") {
        streamingRef.current = false;
        setWaiting(false);
      }
    });
    ws.onopen = () => setConnected(true);
    ws.onclose = () => setConnected(false);
    wsRef.current = ws;
    return () => ws.close();
  }, [sessionId]);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, waiting]);

  function send() {
    const text = input.trim();
    if (!text || !wsRef.current || !connected) return;
    setMessages((m) => [...m, { role: "user", kind: "text", text }]);
    sendMessage(wsRef.current, text);
    setInput("");
    setWaiting(true);
    streamingRef.current = false;
  }

  return (
    <div className="card flex h-full flex-col overflow-hidden">
      <div className="flex items-center gap-2 border-b border-line px-4 py-3">
        <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-primary-soft text-primary-dark">
          <Bot size={16} />
        </span>
        <p className="font-display text-base text-ink">Assistant</p>
        <span className={`ml-auto h-2 w-2 rounded-full transition ${connected ? "bg-primary" : "bg-line"}`} />
      </div>

      <div className="flex-1 space-y-3 overflow-y-auto p-4">
        <AnimatePresence initial={false}>
          {messages.map((m, i) => (
            <motion.div
              key={i}
              layout
              initial={{ opacity: 0, y: 10, scale: 0.98 }}
              animate={{ opacity: 1, y: 0, scale: 1 }}
              className={m.role === "user" ? "flex justify-end" : "flex justify-start"}
            >
              <Bubble m={m} />
            </motion.div>
          ))}
        </AnimatePresence>

        {waiting && (
          <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="flex items-center gap-1.5 px-1">
            {[0, 1, 2].map((d) => (
              <motion.span
                key={d}
                className="h-2 w-2 rounded-full bg-muted/60"
                animate={{ y: [0, -4, 0] }}
                transition={{ duration: 0.6, repeat: Infinity, delay: d * 0.15 }}
              />
            ))}
          </motion.div>
        )}
        <div ref={endRef} />
      </div>

      <div className="flex gap-2 border-t border-line p-3">
        <input
          className="field"
          placeholder={connected ? "Type a message…" : "Connecting…"}
          value={input}
          disabled={!connected}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && send()}
        />
        <button className="btn-primary" disabled={!connected || !input.trim()} onClick={send}>
          <Send size={16} />
        </button>
      </div>
    </div>
  );
}

function Bubble({ m }: { m: ChatMessage }) {
  if (m.kind === "text") {
    return (
      <div
        className={`max-w-[85%] whitespace-pre-wrap rounded-2xl px-3.5 py-2 text-sm ${
          m.role === "user" ? "bg-primary text-white" : "bg-surface text-ink"
        }`}
      >
        {m.text}
      </div>
    );
  }
  if (m.kind === "doctors") {
    return (
      <div className="max-w-[90%] space-y-2">
        {m.items.slice(0, 3).map((d) => (
          <div key={d.doctor_id} className="rounded-xl border border-line bg-white px-3 py-2 text-sm">
            <p className="flex items-center gap-1.5 font-medium text-ink">
              <Stethoscope size={13} className="text-primary" /> Dr. {d.doctor_name}
            </p>
            <p className="text-xs text-muted">
              {d.specialty} · {d.hospital_name} · ₹{d.consultation_fee}
            </p>
          </div>
        ))}
      </div>
    );
  }
  if (m.kind === "slots") {
    return (
      <div className="flex max-w-[90%] flex-wrap gap-1.5">
        {m.slots.slice(0, 8).map((s) => (
          <span key={s.slot_start} className="rounded-lg border border-line bg-white px-2.5 py-1 text-xs text-ink">
            {s.label}
          </span>
        ))}
      </div>
    );
  }
  return (
    <div className="rounded-xl bg-primary-soft px-3.5 py-2 text-sm text-primary-dark">
      ✓ Confirmed · <span className="font-mono">{m.code}</span>
    </div>
  );
}
