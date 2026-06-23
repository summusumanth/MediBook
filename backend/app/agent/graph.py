"""Deep-agent assembly.

The deep agent IS the supervisor: its built-in planning + `task` delegation
routes to the sub-agents below. We keep ONE shared model (gpt-4o-mini).

Determinism note: Booking/Manage tools are deterministic at the DB layer, so
even though they're reachable through sub-agents, the model cannot bypass the
slot/transaction guarantees. Promote them to CompiledSubAgents (a hand-built
LangGraph graph passed via the `graph` key) when you want hard step control.

This module is defensive: if deepagents/langchain isn't installed or no
OPENAI_API_KEY is set, `get_agent()` returns None and the chat layer degrades
gracefully (REST booking still works without an LLM).
"""
from __future__ import annotations

import logging
import os

from app.core.config import get_settings
from app.agent import tools as T

log = logging.getLogger("agent")
settings = get_settings()

_agent = None
_built = False

SUPERVISOR_PROMPT = """You are a careful medical appointment assistant for \
Andhra Pradesh and Telangana, India. You help patients find doctors, check \
real availability, book appointments, and answer factual questions.

Rules:
- You do NOT diagnose, prescribe, or give treatment advice.
- Keep replies concise and warm. Confirm hospital, doctor, date and time \
  before booking.
- Delegate work to sub-agents: 'discovery' to find/rank doctors, 'booking' to \
  check slots and book, 'manage' to cancel/reschedule, 'research' for factual \
  web questions.
- Never invent slot times or doctor statistics — only use tool results. For \
  research answers, cite source URLs and add a brief disclaimer.
- All times are Asia/Kolkata.
"""

SUBAGENTS = lambda model: [
    {
        "name": "discovery",
        "description": "Finds and ranks doctors/hospitals for a problem or specialty near a city.",
        "system_prompt": "Find the best-matching doctors. Map the problem to a specialty, "
        "then rank by distance, availability, rating and language. Return clear options.",
        "tools": T.DISCOVERY_TOOLS,
        "model": model,
    },
    {
        "name": "booking",
        "description": "Checks real slot availability and books appointments transactionally.",
        "system_prompt": "Only offer slots returned by get_slots. Confirm details, then book. "
        "Report the confirmation code. Never fabricate availability.",
        "tools": T.BOOKING_TOOLS,
        "model": model,
    },
    {
        "name": "manage",
        "description": "Cancels or reschedules an existing appointment by confirmation code.",
        "system_prompt": "Cancel or reschedule using the confirmation code. Confirm the change.",
        "tools": T.MANAGE_TOOLS,
        "model": model,
    },
    {
        "name": "research",
        "description": "Answers factual questions via web search with citations.",
        "system_prompt": "Use web_search. Summarize findings in your own words, cite source "
        "URLs, and add a short disclaimer. Never use this for slot availability.",
        "tools": T.RESEARCH_TOOLS,
        "model": model,
    },
]


def get_agent():
    """Lazily build and cache the deep agent. Returns None if unavailable."""
    global _agent, _built
    if _built:
        return _agent
    _built = True

    if not settings.agent_enabled:
        log.warning("Agent disabled: OPENAI_API_KEY not set. Chat will degrade.")
        return None

    # Make keys visible to the underlying SDKs.
    os.environ.setdefault("OPENAI_API_KEY", settings.openai_api_key)
    if settings.tavily_api_key:
        os.environ.setdefault("TAVILY_API_KEY", settings.tavily_api_key)

    try:
        from deepagents import create_deep_agent
        from langchain.chat_models import init_chat_model

        # Durable conversation threads. Swap MemorySaver for AsyncPostgresSaver
        # (langgraph.checkpoint.postgres) in production to survive restarts.
        checkpointer = None
        try:
            from langgraph.checkpoint.memory import MemorySaver

            checkpointer = MemorySaver()
        except Exception:  # noqa: BLE001
            pass

        model = init_chat_model(settings.openai_model, model_provider="openai")
        kwargs = dict(
            model=model,
            tools=[T.classify_specialty],
            system_prompt=SUPERVISOR_PROMPT,
            subagents=SUBAGENTS(model),
        )
        if checkpointer is not None:
            kwargs["checkpointer"] = checkpointer
        _agent = create_deep_agent(**kwargs)
        log.info("Deep agent built with model=%s", settings.openai_model)
    except Exception as e:  # library API drift, missing deps, etc.
        log.exception("Failed to build deep agent: %s", e)
        _agent = None
    return _agent
