from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.api.v1.admin import router as admin_router
from app.api.v1.auth import router as auth_router
from app.api.v1.routes import router as api_router
from app.api.v1.uploads import router as uploads_router
from app.core.config import get_settings
from app.core.logging import RequestIdMiddleware, configure_logging
from app.db.session import Base, SessionLocal, engine
from app.seed.seed import seed_if_empty
from app.ws.chat import router as ws_router

configure_logging()
log = logging.getLogger("main")
settings = get_settings()


async def _ensure_trgm_index() -> None:
    """Enable pg_trgm + GIN index on doctor names for fast fuzzy search."""
    try:
        async with engine.begin() as conn:
            await conn.execute(text("CREATE EXTENSION IF NOT EXISTS pg_trgm"))
            await conn.execute(
                text("CREATE INDEX IF NOT EXISTS ix_doctors_name_trgm "
                     "ON doctors USING gin (full_name gin_trgm_ops)")
            )
    except Exception as e:  # noqa: BLE001
        log.warning("Could not create trigram index (non-fatal): %s", e)


@asynccontextmanager
async def lifespan(app: FastAPI):
    import app.models  # noqa: F401

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    await _ensure_trgm_index()
    async with SessionLocal() as db:
        await seed_if_empty(db)
    yield


app = FastAPI(title="Doctor Appointment Agent — AP & TG", lifespan=lifespan)

app.add_middleware(RequestIdMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)
app.include_router(auth_router)
app.include_router(admin_router)
app.include_router(uploads_router)
app.include_router(ws_router)


@app.get("/")
async def root():
    return {"service": "doctor-agent", "docs": "/docs"}
