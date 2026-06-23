import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import toast from "react-hot-toast";
import { Search, ArrowLeft, ShieldCheck, CalendarCheck } from "lucide-react";
import { api } from "../lib/api";
import type { AppointmentOut, DoctorCard as Doc, SearchResponse } from "../types";
import { DoctorCard } from "./DoctorCard";
import { SlotPicker } from "./SlotPicker";
import { DoctorSkeleton, SuccessCheck } from "./Skeleton";

const CITIES = ["Hyderabad", "Secunderabad", "Warangal", "Visakhapatnam", "Vijayawada", "Guntur", "Tirupati"];
type Step = "find" | "choose" | "details" | "otp" | "done";
const ORDER: Step[] = ["find", "choose", "details", "done"];

const slide = {
  initial: { opacity: 0, x: 24 },
  animate: { opacity: 1, x: 0 },
  exit: { opacity: 0, x: -24 },
};

export function BookingWizard() {
  const [step, setStep] = useState<Step>("find");
  const [problem, setProblem] = useState("");
  const [city, setCity] = useState("Hyderabad");
  const [language, setLanguage] = useState("");

  const [search, setSearch] = useState<SearchResponse | null>(null);
  const [doctor, setDoctor] = useState<Doc | null>(null);
  const [slot, setSlot] = useState<string | null>(null);

  const [patient, setPatient] = useState({ name: "", phone: "", age: "", email: "" });
  const [otp, setOtp] = useState("");
  const [verified, setVerified] = useState(false);
  const [appt, setAppt] = useState<AppointmentOut | null>(null);
  const [busy, setBusy] = useState(false);

  async function runSearch() {
    setBusy(true);
    try {
      const res = await api.search({ problem, city, language: language || undefined });
      setSearch(res);
      setStep("choose");
      if (res.urgency !== "routine") toast(`Flagged ${res.urgency} — consider seeing someone soon.`, { icon: "⚠️" });
    } catch (e: any) {
      toast.error(e.message);
    } finally {
      setBusy(false);
    }
  }

  async function startVerify() {
    if (!patient.name.trim() || !patient.phone.trim()) {
      toast.error("Name and phone are required.");
      return;
    }
    if (verified) return doBook();
    setBusy(true);
    try {
      await api.sendOtp(patient.phone);
      setStep("otp");
      toast("Code sent — check the backend console in dev.", { icon: "📲" });
    } catch (e: any) {
      toast.error(e.message);
    } finally {
      setBusy(false);
    }
  }

  async function confirmOtp() {
    setBusy(true);
    try {
      await api.verifyOtp(patient.phone, otp);
      setVerified(true);
      toast.success("Phone verified");
      await doBook();
    } catch (e: any) {
      toast.error(e.message);
    } finally {
      setBusy(false);
    }
  }

  async function doBook() {
    if (!doctor || !slot) return;
    setBusy(true);
    try {
      const res = await api.book({
        doctor_id: doctor.doctor_id,
        slot_start: slot,
        patient: {
          name: patient.name,
          phone: patient.phone,
          age: patient.age ? Number(patient.age) : undefined,
          email: patient.email || undefined,
        },
        client_request_id: crypto.randomUUID(),
      });
      setAppt(res);
      setStep("done");
      toast.success("Appointment confirmed");
    } catch (e: any) {
      toast.error(e.message);
    } finally {
      setBusy(false);
    }
  }

  function reset() {
    setStep("find");
    setSearch(null);
    setDoctor(null);
    setSlot(null);
    setAppt(null);
    setProblem("");
    setOtp("");
  }

  return (
    <div className="card p-6">
      <StepRail step={step} />

      <AnimatePresence mode="wait">
        {step === "find" && (
          <motion.div key="find" {...slide} className="space-y-4">
            <div>
              <label className="mb-1.5 block text-sm font-medium text-ink">What's the problem?</label>
              <textarea
                className="field min-h-[84px] resize-none"
                placeholder="e.g. chest pain since morning, or fever for my 4-year-old"
                value={problem}
                onChange={(e) => setProblem(e.target.value)}
              />
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="mb-1.5 block text-sm font-medium text-ink">City</label>
                <select className="field" value={city} onChange={(e) => setCity(e.target.value)}>
                  {CITIES.map((c) => (
                    <option key={c}>{c}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="mb-1.5 block text-sm font-medium text-ink">Language</label>
                <select className="field" value={language} onChange={(e) => setLanguage(e.target.value)}>
                  <option value="">Any</option>
                  <option value="te">Telugu</option>
                  <option value="en">English</option>
                  <option value="hi">Hindi</option>
                </select>
              </div>
            </div>
            <button className="btn-primary" disabled={!problem.trim() || busy} onClick={runSearch}>
              <Search size={16} /> {busy ? "Finding doctors…" : "Find doctors"}
            </button>
          </motion.div>
        )}

        {step === "choose" && search && (
          <motion.div key="choose" {...slide}>
            <p className="mb-3 text-sm text-muted">
              Matched specialty: <span className="font-medium text-ink">{search.specialty}</span>
              {search.urgency !== "routine" && (
                <span className="ml-2 rounded-full bg-accent-soft px-2 py-0.5 text-xs text-accent-dark">
                  {search.urgency}
                </span>
              )}
            </p>
            <div className="grid gap-3 sm:grid-cols-2">
              {busy && [0, 1, 2, 3].map((i) => <DoctorSkeleton key={i} />)}
              {search.results.map((d, i) => (
                <DoctorCard
                  key={d.doctor_id}
                  doc={d}
                  index={i}
                  selected={doctor?.doctor_id === d.doctor_id}
                  onSelect={() => {
                    setDoctor(d);
                    setSlot(null);
                  }}
                />
              ))}
              {search.results.length === 0 && (
                <p className="text-sm text-muted">No doctors for that specialty in {city}. Try another city.</p>
              )}
            </div>

            <AnimatePresence>
              {doctor && (
                <motion.div
                  initial={{ opacity: 0, height: 0 }}
                  animate={{ opacity: 1, height: "auto" }}
                  exit={{ opacity: 0, height: 0 }}
                  className="mt-5 border-t border-line pt-4"
                >
                  <p className="mb-2 text-sm font-medium text-ink">Pick a time with Dr. {doctor.doctor_name}</p>
                  <SlotPicker doctorId={doctor.doctor_id} selected={slot} onPick={setSlot} />
                </motion.div>
              )}
            </AnimatePresence>

            <div className="mt-5 flex gap-2">
              <button className="btn-ghost" onClick={() => setStep("find")}>
                <ArrowLeft size={16} /> Back
              </button>
              <button className="btn-primary" disabled={!slot} onClick={() => setStep("details")}>
                Continue
              </button>
            </div>
          </motion.div>
        )}

        {step === "details" && doctor && slot && (
          <motion.div key="details" {...slide} className="space-y-4">
            <div className="rounded-xl bg-primary-soft px-4 py-3 text-sm text-primary-dark">
              Dr. {doctor.doctor_name} · {doctor.hospital_name} ·{" "}
              {new Date(slot).toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short" })}
            </div>
            <div className="grid grid-cols-2 gap-3">
              <input className="field col-span-2" placeholder="Full name" value={patient.name}
                onChange={(e) => setPatient({ ...patient, name: e.target.value })} />
              <input className="field" placeholder="Phone" value={patient.phone}
                onChange={(e) => setPatient({ ...patient, phone: e.target.value })} />
              <input className="field" placeholder="Age" value={patient.age}
                onChange={(e) => setPatient({ ...patient, age: e.target.value })} />
              <input className="field col-span-2" placeholder="Email (optional)" value={patient.email}
                onChange={(e) => setPatient({ ...patient, email: e.target.value })} />
            </div>
            <div className="flex gap-2">
              <button className="btn-ghost" onClick={() => setStep("choose")}>
                <ArrowLeft size={16} /> Back
              </button>
              <button className="btn-primary" disabled={busy} onClick={startVerify}>
                <ShieldCheck size={16} /> {verified ? "Confirm booking" : "Verify & book"}
              </button>
            </div>
          </motion.div>
        )}

        {step === "otp" && (
          <motion.div key="otp" {...slide} className="space-y-4 text-center">
            <ShieldCheck size={32} className="mx-auto text-primary" />
            <p className="font-display text-lg text-ink">Verify your phone</p>
            <p className="text-sm text-muted">
              Enter the 6-digit code sent to {patient.phone}.<br />
              <span className="text-xs">(Dev: it's printed in the backend console.)</span>
            </p>
            <input
              className="field mx-auto max-w-[200px] text-center text-lg tracking-[0.4em]"
              placeholder="••••••"
              maxLength={6}
              value={otp}
              onChange={(e) => setOtp(e.target.value.replace(/\D/g, ""))}
            />
            <div className="flex justify-center gap-2">
              <button className="btn-ghost" onClick={() => setStep("details")}>Back</button>
              <button className="btn-primary" disabled={otp.length < 4 || busy} onClick={confirmOtp}>
                {busy ? "Verifying…" : "Verify & book"}
              </button>
            </div>
          </motion.div>
        )}

        {step === "done" && appt && (
          <motion.div key="done" {...slide} className="py-2 text-center">
            <SuccessCheck />
            <p className="mt-3 font-display text-xl text-ink">Appointment confirmed</p>
            <p className="mt-1 text-sm text-muted">
              Code <span className="font-mono font-medium text-ink">{appt.confirmation_code}</span>
            </p>
            <p className="mt-1 flex items-center justify-center gap-1.5 text-sm text-muted">
              <CalendarCheck size={14} />
              {new Date(appt.slot_start).toLocaleString("en-IN", { dateStyle: "full", timeStyle: "short" })}
            </p>
            <button className="btn-primary mt-5" onClick={reset}>Book another</button>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}

function StepRail({ step }: { step: Step }) {
  const labels: Record<string, string> = { find: "Describe", choose: "Choose", details: "Details", done: "Done" };
  const effective = step === "otp" ? "details" : step;
  const idx = ORDER.indexOf(effective as Step);
  return (
    <div className="mb-6 flex items-center gap-2">
      {ORDER.map((s, i) => (
        <div key={s} className="flex flex-1 items-center gap-2">
          <motion.span
            animate={{ scale: i === idx ? 1.1 : 1 }}
            className={`flex h-6 w-6 items-center justify-center rounded-full text-xs ${
              i <= idx ? "bg-primary text-white" : "bg-line text-muted"
            }`}
          >
            {i + 1}
          </motion.span>
          <span className={`text-xs ${i <= idx ? "text-ink" : "text-muted"}`}>{labels[s]}</span>
          {i < ORDER.length - 1 && (
            <span className="relative h-px flex-1 bg-line">
              <motion.span
                className="absolute inset-0 bg-primary"
                initial={{ scaleX: 0 }}
                animate={{ scaleX: i < idx ? 1 : 0 }}
                style={{ originX: 0 }}
              />
            </span>
          )}
        </div>
      ))}
    </div>
  );
}
