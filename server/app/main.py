from fastapi import FastAPI

from app.api import health


def create_app() -> FastAPI:
    app = FastAPI(
        title="Detector API",
        version="0.1.0",
        description=(
            "Estimates the probability that a text was AI-generated. "
            "Results are probabilities with explanations, never proof of authorship."
        ),
    )
    app.include_router(health.router)
    return app


app = create_app()
