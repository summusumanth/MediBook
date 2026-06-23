import { motion } from "framer-motion";
import { Star, MapPin, IndianRupee, Languages, CheckCircle2 } from "lucide-react";
import type { DoctorCard as Doc } from "../types";

const LANG: Record<string, string> = { te: "Telugu", en: "English", hi: "Hindi" };

export function DoctorCard({
  doc,
  selected,
  onSelect,
  index = 0,
}: {
  doc: Doc;
  selected: boolean;
  onSelect: () => void;
  index?: number;
}) {
  return (
    <motion.button
      layout
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.06, type: "spring", stiffness: 260, damping: 24 }}
      whileHover={{ y: -3 }}
      whileTap={{ scale: 0.99 }}
      onClick={onSelect}
      className={`card w-full p-4 text-left transition ${
        selected ? "border-primary ring-2 ring-primary/25 shadow-lift" : "hover:border-primary/50"
      }`}
    >
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="font-display text-lg leading-tight text-ink">Dr. {doc.doctor_name}</p>
          <p className="text-sm text-muted">{doc.specialty}</p>
        </div>
        <span className="inline-flex items-center gap-1 rounded-full bg-primary-soft px-2.5 py-1 text-xs font-medium text-primary-dark">
          <Star size={12} className="fill-primary text-primary" /> {doc.rating.toFixed(1)}
        </span>
      </div>

      <p className="mt-2 flex items-center gap-1.5 text-sm text-ink">
        <MapPin size={14} className="text-muted" /> {doc.hospital_name}
      </p>
      <p className="ml-5 text-xs text-muted">{doc.address}</p>

      <div className="mt-3 flex flex-wrap items-center gap-2 text-xs">
        <span className="chip inline-flex items-center gap-1">
          <IndianRupee size={11} />
          {doc.consultation_fee}
        </span>
        {doc.distance_km != null && <span className="chip">{doc.distance_km} km</span>}
        <span className="chip inline-flex items-center gap-1">
          <Languages size={11} />
          {doc.languages.map((l) => LANG[l] ?? l).join(", ")}
        </span>
        {doc.has_availability ? (
          <span className="inline-flex items-center gap-1 rounded-full bg-primary-soft px-2 py-0.5 text-primary-dark">
            <CheckCircle2 size={11} /> Slots open
          </span>
        ) : (
          <span className="rounded-full bg-accent-soft px-2 py-0.5 text-accent-dark">Limited</span>
        )}
      </div>
    </motion.button>
  );
}
