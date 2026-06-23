"""WebSocket chat endpoint.

Flow per message: emergency guard (deterministic) -> deep agent -> reply.
Emits structured card events (hospital_options / slot_options) when the agent's
discovery/booking tools return, so the UI can render rich cards from chat too.
Threads persist via the agent checkpointer keyed by session_id.
"""
from __future__ import annotations

import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.agent import emergency
from app.agent.graph import get_agent
from app.core.config import get_settings
from app.core.security import decode_token

log = logging.getLogger("ws")
settings = get_settings()
router = APIRouter()

NO_AGENT_MSG = (
    "The conversational assistant isn't configured yet (set OPENAI_API_KEY). "
    "You can still search and book using the panel on the left."
)


def _extract_text(message) -> str:
    content = getattr(message, "content", message)
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = [
            (b.get("text", "") if isinstance(b, dict) and b.get("type") == "text" else (b if isinstance(b, str) else ""))
            for b in content
        ]
        return "\n".join(p for p in parts if p)
    return str(content)


def _structured_event(tool_name: str, output) -> dict | None:
    """Map a finished tool call to a UI event, when shape is recognizable."""
    try:
        if tool_name == "find_doctors" and isinstance(output, list):
            return {"type": "hospital_options", "items": output}
        if tool_name == "get_slots" and isinstance(output, list):
            return {"type": "slot_options", "slots": output}
        if tool_name == "book_appointment" and isinstance(output, dict) and output.get("confirmation_code"):
            return {"type": "appointment_confirmed", **output}
    except Exception:  # noqa: BLE001
        return None
    return None


@router.websocket("/ws/chat/{session_id}")
async def chat(ws: WebSocket, session_id: str):
    # Optional JWT auth via ?token=...
    token = ws.query_params.get("token")
    claims = decode_token(token) if token else None
    if settings.auth_required and not claims:
        await ws.close(code=4401)
        return

    await ws.accept()
    agent = get_agent()
    cfg = {"configurable": {"thread_id": session_id}}

    try:
        while True:
            data = await ws.receive_json()
            if data.get("type") != "user_message":
                continue
            text = (data.get("text") or "").strip()
            if not text:
                continue

            warn = emergency.check(text)
            if warn:
                await ws.send_json({"type": "assistant_delta", "text": warn})
                await ws.send_json({"type": "done"})
                continue

            if agent is None:
                await ws.send_json({"type": "assistant_delta", "text": NO_AGENT_MSG})
                await ws.send_json({"type": "done"})
                continue

            reply = ""
            try:
                # Best-effort structured streaming via astream_events.
                streamed = False
                if hasattr(agent, "astream_events"):
                    try:
                        async for ev in agent.astream_events(
                            {"messages": [{"role": "user", "content": text}]}, config=cfg, version="v2"
                        ):
                            kind = ev.get("event")
                            if kind == "on_tool_end":
                                out = ev.get("data", {}).get("output")
                                evt = _structured_event(ev.get("name", ""), out)
                                if evt:
                                    await ws.send_json(evt)
                            elif kind == "on_chat_model_stream":
                                chunk = ev.get("data", {}).get("chunk")
                                piece = _extract_text(chunk) if chunk is not None else ""
                                if piece:
                                    reply += piece
                                    await ws.send_json({"type": "assistant_delta", "text": piece})
                        streamed = True
                    except Exception as e:  # noqa: BLE001
                        log.warning("astream_events unsupported, falling back: %s", e)

                if not streamed:
                    result = await agent.ainvoke(
                        {"messages": [{"role": "user", "content": text}]}, config=cfg
                    )
                    reply = _extract_text(result["messages"][-1])
                    await ws.send_json({"type": "assistant_delta", "text": reply})
            except Exception as e:  # noqa: BLE001
                log.exception("agent error: %s", e)
                await ws.send_json(
                    {"type": "assistant_delta", "text": "Sorry, something went wrong. Please try again."}
                )

            await ws.send_json({"type": "done"})
    except WebSocketDisconnect:
        log.info("ws disconnected: %s", session_id)
