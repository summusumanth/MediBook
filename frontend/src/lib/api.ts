import type {
  AppointmentOut,
  Patient,
  SearchResponse,
  SlotResponse,
} from "../types";

const BASE = import.meta.env.VITE_API_BASE ?? "http://localhost:8000";

let token: string | null = null;
export function setToken(t: string | null) {
  token = t;
}

function headers(json = true): HeadersInit {
  const h: Record<string, string> = {};
  if (json) h["Content-Type"] = "application/json";
  if (token) h["Authorization"] = `Bearer ${token}`;
  return h;
}

async function parse<T>(res: Response): Promise<T> {
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail ?? `Request failed (${res.status})`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  base: BASE,
  get token() {
    return token;
  },

  async createSession(): Promise<{ session_id: string; thread_id: string }> {
    return parse(await fetch(`${BASE}/api/v1/sessions`, { method: "POST", headers: headers() }));
  },

  async search(payload: {
    problem?: string;
    specialty?: string;
    city?: string;
    language?: string;
  }): Promise<SearchResponse> {
    return parse(
      await fetch(`${BASE}/api/v1/search`, {
        method: "POST",
        headers: headers(),
        body: JSON.stringify(payload),
      }),
    );
  },

  async slots(doctorId: string, date: string): Promise<SlotResponse> {
    return parse(await fetch(`${BASE}/api/v1/doctors/${doctorId}/slots?date=${date}`, { headers: headers(false) }));
  },

  async book(payload: {
    doctor_id: string;
    slot_start: string;
    patient: Patient;
    client_request_id?: string;
  }): Promise<AppointmentOut> {
    return parse(
      await fetch(`${BASE}/api/v1/appointments`, {
        method: "POST",
        headers: headers(),
        body: JSON.stringify(payload),
      }),
    );
  },

  async sendOtp(phone: string): Promise<{ sent: boolean }> {
    return parse(
      await fetch(`${BASE}/api/v1/otp/send`, {
        method: "POST",
        headers: headers(),
        body: JSON.stringify({ phone }),
      }),
    );
  },

  async verifyOtp(phone: string, code: string): Promise<{ verified: boolean; token: string }> {
    const r = await parse<{ verified: boolean; token: string }>(
      await fetch(`${BASE}/api/v1/otp/verify`, {
        method: "POST",
        headers: headers(),
        body: JSON.stringify({ phone, code }),
      }),
    );
    setToken(r.token);
    return r;
  },
};
