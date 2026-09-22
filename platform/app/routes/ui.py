"""UI routes — serves the Epimetheus Red dashboard as static assets."""
from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import FileResponse
from starlette.staticfiles import StaticFiles

_WEB_DIR = Path(__file__).resolve().parent.parent / "web"

router = APIRouter()


def mount_static(app) -> None:
    """Mount /static to serve CSS/JS assets. Call from main.py."""
    app.mount("/static", StaticFiles(directory=str(_WEB_DIR)), name="static")


@router.get("/", include_in_schema=False)
async def index():
    return FileResponse(str(_WEB_DIR / "index.html"), media_type="text/html")
