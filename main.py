"""ASGI entrypoint exposing the FastAPI app from backend.api for Vercel."""

from backend.api import app

__all__ = ["app"]
