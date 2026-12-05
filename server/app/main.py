from fastapi import FastAPI

from app.api import health, me, purchases, scans
from app.core.observability import init_sentry


def create_app() -> FastAPI:
    init_sentry()
    app = FastAPI(
        title="Detector API",
        version="0.2.0",
        description=(
            "Estimates the probability that a text was AI-generated. "
            "Results are probabilities with explanations, never proof of authorship."
        ),
    )
    app.include_router(health.router)
    app.include_router(scans.router)
    app.include_router(me.router)
    app.include_router(purchases.router)
    return app


app = create_app()
