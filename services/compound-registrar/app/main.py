from fastapi import FastAPI

from app.api.errors import register_exception_handlers
from app.api.middleware import register_request_middleware
from app.api.routes import compounds, health, register, validate
from app.services.registration import RegistrationService
from app.chemistry.interface import ChemistryEngine
from app.chemistry.mock_engine import MockChemistryEngine
from app.config import Settings, get_settings
from app.db.database import init_database, make_engine, make_session_factory
from app.logging_setup import setup_logging

API_PREFIX = "/api/v1/ai/compound-registrar"


def build_engine(settings: Settings) -> ChemistryEngine:
    """Pick the chemistry engine named in settings."""
    if settings.chemistry_engine == "mock":
        return MockChemistryEngine()
    raise ValueError(f"Unknown chemistry engine: {settings.chemistry_engine}")


def create_app(settings: Settings | None = None, engine: ChemistryEngine | None = None) -> FastAPI:
    """Build and wire the application.

    Tests pass their own settings or a fake engine; production uses the defaults.
    """
    settings = settings or get_settings()
    setup_logging(settings.log_level)
    if settings.jwt_secret is None or not settings.jwt_secret.get_secret_value():
        # Fail fast: never run with authentication silently broken or a made-up secret.
        raise RuntimeError(
            "JWT secret not configured. Set REGISTRAR_JWT_SECRET (the dev secret from the platform's .env.example)."
        )
    engine = engine or build_engine(settings)

    app = FastAPI(
        title="Compound Registrar",
        version=settings.service_version,
        # Document responses with the model fields (our custom serializer would hide them otherwise).
        separate_input_output_schemas=False,
    )
    app.state.settings = settings
    app.state.engine = engine

    db_engine = make_engine(settings.database_url)
    init_database(db_engine)  # creates tables + immutability triggers if missing
    app.state.db_engine = db_engine
    app.state.session_factory = make_session_factory(db_engine)
    app.state.registration_service = RegistrationService(
        engine, app.state.session_factory, settings.form_id_namespace
    )
    # e.g. compound-registrar-0.1.0+rdkit-2025.09.2 (shown in every response's meta)
    app.state.model_version = f"{settings.service_name}-{settings.service_version}+{engine.version}"

    register_exception_handlers(app)
    register_request_middleware(app)
    app.include_router(health.router, prefix=API_PREFIX)
    app.include_router(validate.router, prefix=API_PREFIX)
    app.include_router(register.router, prefix=API_PREFIX)
    app.include_router(compounds.router, prefix=API_PREFIX)
    return app


app = create_app()  # what uvicorn imports: "app.main:app"
