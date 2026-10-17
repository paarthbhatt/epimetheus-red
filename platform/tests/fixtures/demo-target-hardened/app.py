"""Minimal safe target used when the optional hardened checkout is absent."""

from fastapi import FastAPI

app = FastAPI(title="Safe Demo Target")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
