"""Voice pipeline scaffold (Pipecat).

STATUS: wired but NOT runnable in this build. It needs:
  - pip install: pipecat-ai, and the SARVAM/CARTESIA/Silero plugins
  - SARVAM_API_KEY, CARTESIA_API_KEY in the environment
  - a transport (WebSocket or WebRTC) connected to the frontend mic/speaker
  - live testing against the providers (cannot be verified offline)

The flow mirrors the design doc:
  mic -> Silero VAD -> SARVAM STT -> Agent Harness -> CARTESIA TTS -> speaker

`handle_transcript` is the bridge into the same deep agent used by text chat,
so voice and text share one brain. Replace the provider imports below with the
actual plugin classes from your installed pipecat version (the API evolves).
"""
from __future__ import annotations

import logging

from app.agent.graph import get_agent
from app.agent import emergency

log = logging.getLogger("voice")

VOICE_SYSTEM_RULES = (
    "Voice mode: reply in at most 2 short sentences. Always speak the "
    "confirmation (hospital, doctor, date, time) before booking."
)


async def handle_transcript(session_id: str, transcript: str) -> str:
    """STT transcript -> agent -> text to be spoken by TTS."""
    warn = emergency.check(transcript)
    if warn:
        return warn
    agent = get_agent()
    if agent is None:
        return "The assistant is not configured yet."
    result = await agent.ainvoke(
        {"messages": [{"role": "user", "content": transcript}]},
        config={"configurable": {"thread_id": session_id}},
    )
    msg = result["messages"][-1]
    content = getattr(msg, "content", msg)
    return content if isinstance(content, str) else str(content)


def build_pipeline(session_id: str):  # pragma: no cover - requires pipecat + keys
    """Assemble the Pipecat pipeline. Uncomment once dependencies/keys exist."""
    raise NotImplementedError(
        "Install pipecat-ai + SARVAM/CARTESIA/Silero plugins, set the API keys, "
        "then wire VAD -> STT -> handle_transcript -> TTS here. See module docstring."
    )
    # Example skeleton (pseudo, version-dependent):
    # from pipecat.pipeline.pipeline import Pipeline
    # from pipecat.transports.network.websocket_server import WebsocketServerTransport
    # from pipecat.vad.silero import SileroVADAnalyzer
    # stt = SarvamSTTService(api_key=os.environ["SARVAM_API_KEY"], language="te-IN")
    # tts = CartesiaTTSService(api_key=os.environ["CARTESIA_API_KEY"])
    # transport = WebsocketServerTransport(vad_analyzer=SileroVADAnalyzer())
    # return Pipeline([transport.input(), stt, agent_processor, tts, transport.output()])
