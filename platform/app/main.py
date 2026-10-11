"""Main FastAPI application factory for Epimetheus Red."""
from __future__ import annotations

import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

try:
    from app.graph.store import init_db
    from app.routes.findings import router as findings_router
    from app.routes.ui import router as ui_router, mount_static
except ImportError:
    from graph.store import init_db
    from routes.findings import router as findings_router
    from routes.ui import router as ui_router, mount_static

_APP_DIR = Path(__file__).resolve().parent
_DATA_DIR = _APP_DIR.parent / "data"
_DB_PATH = _DATA_DIR / "epimetheus.db"

_DEFAULT_CORS_ORIGINS = ("http://127.0.0.1:8099", "http://localhost:8099")


def _cors_origins() -> list[str]:
    """Resolve the CORS allowlist from EPIM_CORS_ORIGINS or the default.

    Comma-separated, no wildcard. A lone "*" is rejected to prevent an
    accidental open policy; fall back to the loopback default instead.
    """
    raw = os.environ.get("EPIM_CORS_ORIGINS", "")
    origins = [o.strip() for o in raw.split(",") if o.strip() and o.strip() != "*"]
    return origins or list(_DEFAULT_CORS_ORIGINS)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Startup and shutdown lifecycle handler."""
    _DATA_DIR.mkdir(parents=True, exist_ok=True)
    init_db(_DB_PATH)
    yield


def create_app() -> FastAPI:
    """FastAPI application factory."""
    app = FastAPI(
        title="Epimetheus Red Platform",
        description="Unified security campaign orchestration and findings API",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=_cors_origins(),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(findings_router)
    app.include_router(ui_router)
    mount_static(app)

    @app.get("/health")
    def health() -> dict[str, bool]:
        return {"ok": True}

    return app


app = create_app()
