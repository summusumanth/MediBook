import { api } from "./api";

export type ChatEvent =
  | { type: "assistant_delta"; text: string }
  | { type: "hospital_options"; items: unknown[] }
  | { type: "slot_options"; slots: unknown[] }
  | { type: "appointment_confirmed"; confirmation_code?: string }
  | { type: "done" }
  | { type: string; [k: string]: unknown };

export function openChatSocket(
  sessionId: string,
  onEvent: (e: ChatEvent) => void,
): WebSocket {
  const wsBase = api.base.replace(/^http/, "ws");
  const tokenQ = api.token ? `?token=${encodeURIComponent(api.token)}` : "";
  const ws = new WebSocket(`${wsBase}/ws/chat/${sessionId}${tokenQ}`);
  ws.onmessage = (m) => {
    try {
      onEvent(JSON.parse(m.data) as ChatEvent);
    } catch {
      /* ignore non-JSON frames */
    }
  };
  return ws;
}

export function sendMessage(ws: WebSocket, text: string) {
  ws.send(JSON.stringify({ type: "user_message", text, mode: "text" }));
}
