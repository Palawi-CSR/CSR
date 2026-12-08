"""Palawi CSR & Donor Management API.

Run from the backend/ folder:
    uvicorn main:app --reload

On Vercel this file is the serverless function itself (see vercel.json at the repo root).
"""

import asyncio
import logging
import os
import sys
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

# Vercel runs the function from the repo root; make the `app` package next to this file importable.
_BACKEND_DIR = str(Path(__file__).resolve().parent)
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.api.routes import files
from app.core.config import get_settings
from app.db.mongodb import close_mongo_connection, connect_to_mongo, get_database
from app.db.seed import seed_database
from app.services import registers

logging.basicConfig(level=logging.INFO)
settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    db = await connect_to_mongo(settings)
    if settings.seed_on_startup:
        await seed_database(db)
    # Load the gate register into memory in the background so the first page load is quick.
    # Not on Vercel: each serverless instance is short-lived, and it would only add database load.
    warm_up = None if os.environ.get("VERCEL") else asyncio.create_task(registers.cached_gate_register(db))
    try:
        yield
    finally:
        if warm_up:
            warm_up.cancel()
        await close_mongo_connection()


app = FastAPI(title=settings.app_name, version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.api_prefix)
app.include_router(files.router)


@app.get("/health", tags=["health"])
async def health() -> dict:
    await get_database().command("ping")
    return {"status": "ok"}
