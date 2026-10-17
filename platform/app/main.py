"""Main FastAPI application factory for Epimetheus Red."""
from __future__ import annotations

from contextlib import asynccontextmanager
import hmac
import os
from pathlib import Path
from typing import AsyncGenerator

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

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

    app.include_router(findings_router)
    app.include_router(ui_router)
    mount_static(app)

    @app.middleware("http")
    async def api_key_gate(request: Request, call_next):
        """Protect state-changing API calls when an operator key is configured.

        Development remains open when ``ER_API_KEY`` is unset or empty. Read-only
        GET endpoints stay public so dashboards and health checks remain usable.
        """
        expected = os.environ.get("ER_API_KEY", "")
        if expected and request.method == "POST":
            authorization = request.headers.get("authorization", "")
            supplied = authorization.removeprefix("Bearer ").strip()
            if not authorization.startswith("Bearer ") or not hmac.compare_digest(supplied, expected):
                return JSONResponse(
                    status_code=401,
                    content={"detail": "Bearer API key required"},
                    headers={"WWW-Authenticate": "Bearer"},
                )
        return await call_next(request)

    @app.get("/health")
    def health() -> dict[str, bool]:
        return {"ok": True}

    return app


app = create_app()
