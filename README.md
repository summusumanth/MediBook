# Doctor Appointment AI Agent — Andhra Pradesh & Telangana

Conversational + form-based appointment booking. Describe symptoms in plain
language → matched to a specialty → real open slots → atomic, OTP-verified
booking. Emergencies are flagged deterministically before anything else.

Stack: **React + Vite + TS + Tailwind + framer-motion** · **FastAPI + async
SQLAlchemy (asyncpg)** · **PostgreSQL 16 + Redis** · **deepagents** supervisor
(gpt-4o-mini) with 5 sub-agents · **Tavily** web search.

## Quick start

```bash
docker compose up -d                      # postgres + redis

cd backend
cp .env.example .env                       # add OPENAI/TAVILY keys if you want chat/research
uv sync                                     # installs deps incl. tzdata (Windows-safe)
uv run uvicorn app.main:app --reload        # http://localhost:8000  (docs at /docs)

cd ../frontend
cp .env.example .env
npm install && npm run dev                  # http://localhost:5173
```

Booking works with **no API keys**. Add `OPENAI_API_KEY` for the chat agent and
a (rotated) `TAVILY_API_KEY` for the research sub-agent. Generate a stable PII
key: `python -c "from cryptography.fernet import Fernet;print(Fernet.generate_key().decode())"`.

## What's implemented (code-level, verified)

- **Data + slot engine** — schedule − holidays − leaves − bookings − manual blocks, IST.
- **Atomic booking** — double-booking blocked by a DB unique partial index; idempotency keys.
- **Cancel / reschedule**, hospital **ranker** (distance, availability, rating, language).
- **Specialty mapping** + **deterministic emergency guard** (never reaches the LLM).
- **Auth** — phone **OTP** → **JWT**; `AUTH_REQUIRED` flag to enforce on booking + WS.
- **PII encryption at rest** (Fernet) for phone/email/address.
- **Rate limiting** + per-phone daily booking quota (Redis, in-memory fallback).
- **Admin API** — doctors, leaves, holidays, manual blocks, today's list, status changes.
- **Report uploads** (size-capped; AV-scan hook), **append-only audit log**.
- **Fuzzy entity resolution** (rapidfuzz + pg_trgm) for "Book Dr. X at Apollo".
- **deepagents** supervisor + Triage/Discovery/Booking/Research/Manage sub-agents, durable
  threads (checkpointer), 24h web-search cache, structured JSON logging + request IDs.
- **Alembic** migration scaffold; **WebSocket** chat with best-effort structured card events.
- **Animated UI** — framer-motion throughout: animated hero, staggered doctor cards, slot
  pills, step rail, OTP screen, animated success check, typing indicator, toasts, skeletons.

## Scaffolded — needs your accounts/infra to go live (clearly marked in code)

- **Voice** (`app/voice/pipeline.py`) — Pipecat + SARVAM STT + CARTESIA TTS + Silero VAD;
  wired to the same agent, but needs provider keys and live testing.
- **Real notifications** — SMS/email/WhatsApp send is stubbed to console/DB; the provider
  interface, retry/backoff, and `.ics` generation are real. Plug in MSG91/Twilio/SendGrid.
- **AV scanning** (upload hook), and **ops** items from the design doc (multi-pod topology,
  read replicas, SLO alerting) are infrastructure, not application code.

## Notes

- Set a stable `PII_ENCRYPTION_KEY` in prod or encrypted data won't survive restarts.
- For production, switch from `create_all` to Alembic and use a Postgres checkpointer.
- This is an informational tool — not medical advice. Emergencies: call 108.
