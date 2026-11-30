import logging

from fastapi import FastAPI

from app.api.errors import register_exception_handlers
from app.api.middleware import register_request_middleware
from app.api.routes import compounds, health, register, search, validate
from app.chemistry.interface import ChemistryEngine, SimilarityIndex
from app.chemistry.mock_engine import MockChemistryEngine
from app.chemistry.mock_similarity import MockSimilarityIndex
from app.config import Settings, get_settings
from app.db import repository as repo
from app.db.database import init_database, make_engine, make_session_factory
from app.logging_setup import setup_logging
from app.services.registration import RegistrationService
from app.services.similarity import SimilarityService

API_PREFIX = "/api/v1/ai/compound-registrar"
logger = logging.getLogger("compound_registrar")


def build_engine(settings: Settings) -> ChemistryEngine:
    """Pick the chemistry engine named in settings."""
    if settings.chemistry_engine == "mock":
        return MockChemistryEngine(settings.mock_fixtures_dir)
    if settings.chemistry_engine == "rdkit":
        from app.chemistry.rdkit_engine.engine import RdkitChemistryEngine  # only when selected: mock mode needs no RDKit

        return RdkitChemistryEngine()
    raise ValueError(f"Unknown chemistry engine: {settings.chemistry_engine}")


def build_similarity_index(settings: Settings) -> SimilarityIndex:
    """Pick the similarity index that goes with the chemistry engine."""
    if settings.chemistry_engine == "mock":
        return MockSimilarityIndex()
    if settings.chemistry_engine == "rdkit":
        from app.chemistry.rdkit_engine.similarity import RdkitSimilarityIndex

        return RdkitSimilarityIndex()
    raise ValueError(f"No similarity index for engine: {settings.chemistry_engine}")


def create_app(
    settings: Settings | None = None,
    engine: ChemistryEngine | None = None,
    index: SimilarityIndex | None = None,
) -> FastAPI:
    """Build and wire the application.

    Tests pass their own settings, engine or index; production uses the defaults.
    """
    settings = settings or get_settings()
    setup_logging(settings.log_level)
    if settings.jwt_secret is None or not settings.jwt_secret.get_secret_value():
        # Fail fast: never run with authentication silently broken or a made-up secret.
        raise RuntimeError(
            "JWT secret not configured. Set REGISTRAR_JWT_SECRET (the dev secret from the platform's .env.example)."
        )
    engine = engine or build_engine(settings)
    index = index if index is not None else build_similarity_index(settings)

    app = FastAPI(
        title="Compound Registrar",
        version=settings.service_version,
        # Document responses with the model fields (our custom serializer would hide them otherwise).
        separate_input_output_schemas=False,
    )
    app.state.settings = settings
    app.state.engine = engine
    app.state.index = index

    db_engine = make_engine(settings.database_url)
    init_database(db_engine)  # creates tables + immutability triggers if missing
    app.state.db_engine = db_engine
    app.state.session_factory = make_session_factory(db_engine)

    # The index lives in memory, so refill it from the database on every start.
    with app.state.session_factory() as session:
        index.rebuild(repo.all_parent_keys(session))
    logger.info("similarity index built", extra={"fields": {"parents": len(index), "index": index.version, "engine": engine.version}})

    app.state.registration_service = RegistrationService(
        engine, app.state.session_factory, settings.form_id_namespace, index
    )
    app.state.similarity_service = SimilarityService(engine, index)
    # e.g. compound-registrar-0.1.0+rdkit-2025.09.2 (shown in every response's meta)
    app.state.model_version = f"{settings.service_name}-{settings.service_version}+{engine.version}"

    register_exception_handlers(app)
    register_request_middleware(app)
    for module in (health, validate, register, search, compounds):
        app.include_router(module.router, prefix=API_PREFIX)
    return app


app = create_app()  # what uvicorn imports: "app.main:app"
