import { motion } from "framer-motion";

export function DoctorSkeleton() {
  return (
    <div className="card space-y-3 p-4">
      <div className="flex items-start justify-between">
        <div className="space-y-2">
          <div className="skeleton h-4 w-36" />
          <div className="skeleton h-3 w-20" />
        </div>
        <div className="skeleton h-6 w-12 rounded-full" />
      </div>
      <div className="skeleton h-3 w-44" />
      <div className="flex gap-2">
        <div className="skeleton h-5 w-14 rounded-full" />
        <div className="skeleton h-5 w-16 rounded-full" />
        <div className="skeleton h-5 w-20 rounded-full" />
      </div>
    </div>
  );
}

export function SlotSkeleton() {
  return (
    <div className="flex flex-wrap gap-2">
      {Array.from({ length: 8 }).map((_, i) => (
        <div key={i} className="skeleton h-8 w-16" />
      ))}
    </div>
  );
}

export function SuccessCheck() {
  return (
    <motion.svg
      width="64"
      height="64"
      viewBox="0 0 64 64"
      initial="hidden"
      animate="visible"
      className="mx-auto"
    >
      <motion.circle
        cx="32"
        cy="32"
        r="28"
        fill="none"
        stroke="#0E7C66"
        strokeWidth="4"
        variants={{
          hidden: { pathLength: 0, opacity: 0 },
          visible: { pathLength: 1, opacity: 1, transition: { duration: 0.5 } },
        }}
      />
      <motion.path
        d="M20 33 L29 42 L45 24"
        fill="none"
        stroke="#0E7C66"
        strokeWidth="4"
        strokeLinecap="round"
        strokeLinejoin="round"
        variants={{
          hidden: { pathLength: 0 },
          visible: { pathLength: 1, transition: { delay: 0.4, duration: 0.4 } },
        }}
      />
    </motion.svg>
  );
}
