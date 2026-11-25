from fastapi import FastAPI

from app.api.errors import register_exception_handlers
from app.api.middleware import register_request_middleware
from app.api.routes import health
from app.config import Settings, get_settings
from app.logging_setup import setup_logging

API_PREFIX = "/api/v1/ai/compound-registrar"


def create_app(settings: Settings | None = None) -> FastAPI:
    """Build and wire the application.

    A factory function lets each test build a fresh app with its own
    settings (and, later, its own database).
    """
    settings = settings or get_settings()
    setup_logging(settings.log_level)

    app = FastAPI(title="Compound Registrar", version=settings.service_version)
    app.state.settings = settings

    register_exception_handlers(app)
    register_request_middleware(app)
    app.include_router(health.router, prefix=API_PREFIX)
    return app


app = create_app()  # what uvicorn imports: "app.main:app"
