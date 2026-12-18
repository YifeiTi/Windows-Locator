from fastapi import FastAPI

from app.api import health


def create_app() -> FastAPI:
    app = FastAPI(title="Window Locator")
    # One router per line, in alphabetical order, so parallel branches merge cleanly.
    app.include_router(health.router, prefix="/api")
    return app


app = create_app()
