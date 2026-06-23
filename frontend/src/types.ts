export interface DoctorCard {
  doctor_id: string;
  doctor_name: string;
  specialty: string;
  languages: string[];
  consultation_fee: number;
  rating: number;
  hospital_id: string;
  hospital_name: string;
  branch: string | null;
  address: string;
  distance_km: number | null;
  has_availability: boolean;
  score: number;
}

export interface SearchResponse {
  specialty: string;
  urgency: string;
  results: DoctorCard[];
}

export interface Slot {
  slot_start: string;
  label: string;
  duration_min: number;
}

export interface SlotResponse {
  doctor_id: string;
  date: string;
  slots: Slot[];
}

export interface Patient {
  name: string;
  phone: string;
  age?: number;
  gender?: string;
  email?: string;
}

export interface AppointmentOut {
  confirmation_code: string;
  doctor_id: string;
  hospital_id: string;
  slot_start: string;
  status: string;
}

export type ChatMessage =
  | { role: "user" | "assistant"; kind: "text"; text: string }
  | { role: "assistant"; kind: "doctors"; items: DoctorCard[] }
  | { role: "assistant"; kind: "slots"; slots: Slot[] }
  | { role: "assistant"; kind: "confirmed"; code: string };
