import { useEffect, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { api } from "../lib/api";
import type { Slot } from "../types";
import { SlotSkeleton } from "./Skeleton";

function nextDays(n: number): { value: string; label: string }[] {
  const out = [];
  const today = new Date();
  for (let i = 0; i < n; i++) {
    const d = new Date(today);
    d.setDate(today.getDate() + i);
    out.push({
      value: d.toISOString().slice(0, 10),
      label: i === 0 ? "Today" : d.toLocaleDateString("en-IN", { weekday: "short", day: "numeric", month: "short" }),
    });
  }
  return out;
}

export function SlotPicker({
  doctorId,
  selected,
  onPick,
}: {
  doctorId: string;
  selected: string | null;
  onPick: (slotStart: string) => void;
}) {
  const days = nextDays(7);
  const [date, setDate] = useState(days[0].value);
  const [slots, setSlots] = useState<Slot[]>([]);
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setErr(null);
    api
      .slots(doctorId, date)
      .then((r) => active && setSlots(r.slots))
      .catch((e) => active && setErr(e.message))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, [doctorId, date]);

  return (
    <div>
      <div className="flex gap-2 overflow-x-auto pb-1">
        {days.map((d) => (
          <button
            key={d.value}
            onClick={() => setDate(d.value)}
            className={`whitespace-nowrap rounded-full px-3 py-1.5 text-xs transition ${
              date === d.value
                ? "bg-primary text-white shadow-soft"
                : "border border-line bg-white text-muted hover:border-primary"
            }`}
          >
            {d.label}
          </button>
        ))}
      </div>

      <div className="mt-3 min-h-[3rem]">
        {loading && <SlotSkeleton />}
        {err && <p className="text-sm text-accent-dark">{err}</p>}
        {!loading && !err && slots.length === 0 && (
          <p className="text-sm text-muted">
            No open slots that day (holiday, leave, or fully booked). Try another date.
          </p>
        )}
        <AnimatePresence mode="popLayout">
          <div className="flex flex-wrap gap-2">
            {!loading &&
              slots.map((s, i) => (
                <motion.button
                  key={s.slot_start}
                  layout
                  initial={{ opacity: 0, scale: 0.9 }}
                  animate={{ opacity: 1, scale: 1 }}
                  transition={{ delay: i * 0.02 }}
                  whileTap={{ scale: 0.95 }}
                  onClick={() => onPick(s.slot_start)}
                  className={`rounded-lg px-3 py-1.5 text-sm transition ${
                    selected === s.slot_start
                      ? "bg-primary text-white shadow-soft"
                      : "border border-line bg-white text-ink hover:border-primary"
                  }`}
                >
                  {s.label}
                </motion.button>
              ))}
          </div>
        </AnimatePresence>
      </div>
    </div>
  );
}
