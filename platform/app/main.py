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
# ``ER_DB_PATH`` is the operator's chosen store location (one file per
# deployment/tenant). It must win over the default: overriding it here would
# silently point every deployment at the same database.
_DEFAULT_DB_PATH = _DATA_DIR / "epimetheus.db"

# Explicit override seam (tests, tooling). ``None`` means "resolve from env".
_DB_PATH: Path | None = None


def _db_path() -> Path:
    if _DB_PATH is not None:
        return _DB_PATH
    configured = os.environ.get("ER_DB_PATH")
    return Path(configured) if configured else _DEFAULT_DB_PATH


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Startup and shutdown lifecycle handler."""
    db_path = _db_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    init_db(db_path)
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
        """Require the operator key for every piece of security data.

        Findings, reports, graphs and engagements are confidential. They are
        readable only with ``Authorization: Bearer <ER_API_KEY>`` — GET
        included, because an unauthenticated read leaks just as much as a
        write. Only ``/health`` and the static app shell are public.

        With no key configured the server refuses to serve data (503) rather
        than silently running open. ``ER_AUTH_ALLOW_ANON=1`` is the explicit
        local/test escape hatch.
        """
        path = request.url.path
        if path == "/health" or path == "/" or path.startswith("/static/") or request.method == "OPTIONS":
            return await call_next(request)

        expected = os.environ.get("ER_API_KEY", "")
        if not expected:
            if os.environ.get("ER_AUTH_ALLOW_ANON") == "1":
                response = await call_next(request)
                response.headers["Cache-Control"] = "no-store"
                return response
            return JSONResponse(
                status_code=503,
                content={
                    "detail": (
                        "This server is not configured with an operator API key "
                        "(ER_API_KEY); refusing to serve security data. Run "
                        "scripts/run-local.sh, which generates one, or set "
                        "ER_AUTH_ALLOW_ANON=1 for an explicit local-only session."
                    )
                },
            )

        authorization = request.headers.get("authorization", "")
        supplied = authorization.removeprefix("Bearer ").strip()
        if not authorization.startswith("Bearer ") or not hmac.compare_digest(supplied, expected):
            return JSONResponse(
                status_code=401,
                content={"detail": "Bearer API key required"},
                headers={"WWW-Authenticate": "Bearer"},
            )
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/health")
    def health() -> dict[str, bool]:
        return {"ok": True}

    return app


app = create_app()
