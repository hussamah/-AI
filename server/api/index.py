"""Vercel entry point: serves the FastAPI app as one Python function."""

from app.main import app

__all__ = ["app"]
