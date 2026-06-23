import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { Toaster } from "react-hot-toast";
import { Stethoscope, ShieldCheck, Sparkles, MapPin } from "lucide-react";
import { api } from "./lib/api";
import { BookingWizard } from "./components/BookingWizard";
import { Chat } from "./components/Chat";

export default function App() {
  const [sessionId, setSessionId] = useState<string | null>(null);

  useEffect(() => {
    api
      .createSession()
      .then((s) => setSessionId(s.session_id))
      .catch(() => setSessionId(null));
  }, []);

  return (
    <div className="min-h-full">
      <Toaster
        position="top-center"
        toastOptions={{
          style: { borderRadius: "12px", background: "#13332C", color: "#fff", fontSize: "14px" },
        }}
      />

      <header className="sticky top-0 z-20 border-b border-line bg-surface/80 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-3.5">
          <div className="flex items-center gap-2.5">
            <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-primary text-white shadow-soft">
              <Stethoscope size={18} />
            </span>
            <div>
              <p className="font-display text-lg leading-none text-ink">MediBook</p>
              <p className="text-xs text-muted">AP &amp; Telangana</p>
            </div>
          </div>
          <span className="hidden items-center gap-1.5 rounded-full border border-line bg-white/70 px-3 py-1 text-xs text-muted sm:inline-flex">
            <MapPin size={12} className="text-primary" /> Andhra Pradesh · Telangana
          </span>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-6 pb-16 pt-10">
        <motion.section
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5 }}
          className="mb-10 text-center"
        >
          <motion.span
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ delay: 0.1 }}
            className="inline-flex items-center gap-1.5 rounded-full border border-line bg-white/70 px-3 py-1 text-xs text-primary-dark"
          >
            <Sparkles size={12} /> AI-guided appointment booking
          </motion.span>
          <h1 className="mt-4 font-display text-4xl leading-tight text-ink sm:text-5xl">
            Find the right doctor,
            <br />
            <span className="bg-gradient-to-r from-primary to-primary-glow bg-clip-text text-transparent">
              book in seconds.
            </span>
          </h1>
          <p className="mx-auto mt-3 max-w-xl text-sm text-muted">
            Describe your symptoms in plain words. We match you to the right specialty, show real open
            slots, and confirm instantly — emergencies are flagged first.
          </p>
          <div className="mt-4 flex flex-wrap items-center justify-center gap-2 text-xs text-muted">
            <span className="inline-flex items-center gap-1 rounded-full bg-white/70 px-3 py-1">
              <ShieldCheck size={12} className="text-primary" /> OTP-verified &amp; encrypted
            </span>
            <span className="rounded-full bg-white/70 px-3 py-1">Real-time availability</span>
            <span className="rounded-full bg-white/70 px-3 py-1">Telugu · English · Hindi</span>
          </div>
        </motion.section>

        <div className="grid items-start gap-6 lg:grid-cols-[1.15fr_0.85fr]">
          <motion.div initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.15 }}>
            <BookingWizard />
          </motion.div>
          <motion.div
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.25 }}
            className="h-[560px] lg:sticky lg:top-24"
          >
            <Chat sessionId={sessionId} />
          </motion.div>
        </div>
      </main>

      <footer className="border-t border-line py-6 text-center text-xs text-muted">
        Informational tool — not a substitute for professional medical advice. In an emergency, call 108.
      </footer>
    </div>
  );
}
