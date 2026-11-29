from fastapi import FastAPI

from app.api.errors import register_exception_handlers
from app.api.middleware import register_request_middleware
from app.api.routes import ask, documents, health
from app.audit import AuditLog
from app.config import Settings, get_settings
from app.ingest import IngestService
from app.logging_setup import setup_logging
from app.retrieval.retriever import CORPUS_DIR
from app.store import DocumentStore

API_PREFIX = "/api/v1/ai/onerayze-assistant"
PLACEHOLDER_SECRET_PREFIX = "replace-me"  # how .env.example starts its example value
MIN_SECRET_LENGTH = 32  # shorter HS256 secrets are easy to guess (PyJWT warns below this too)


def create_app(
    settings: Settings | None = None,
    store: DocumentStore | None = None,
    audit_log: AuditLog | None = None,
) -> FastAPI:
    """Build and wire the application.

    Tests pass their own settings, registry or audit log; production uses the defaults.
    """
    settings = settings or get_settings()
    setup_logging(settings.log_level)
    secret = "" if settings.jwt_secret is None else settings.jwt_secret.get_secret_value()
    if not secret:
        # Fail fast: never run with authentication silently broken or a made-up secret.
        raise RuntimeError(
            "JWT secret not configured. Set ONERAYZE_JWT_SECRET (the dev secret from the platform's .env.example)."
        )
    if secret.startswith(PLACEHOLDER_SECRET_PREFIX):
        # The value in .env.example is public in the repository: anyone could sign a token with it.
        raise RuntimeError("ONERAYZE_JWT_SECRET is still the placeholder from .env.example. Set a real dev secret.")
    if len(secret) < MIN_SECRET_LENGTH:
        raise RuntimeError(f"ONERAYZE_JWT_SECRET is shorter than {MIN_SECRET_LENGTH} characters. Use a longer one.")
    # Same corpus folder the search reads, so the registry and the search always agree.
    store = store or DocumentStore.from_corpus(CORPUS_DIR)
    audit_log = audit_log or AuditLog(settings.audit_log_path)
    audit_log.check_writable()  # fail now, not on the first ingest, if the audit file cannot be written

    app = FastAPI(
        title="OneRayze Assistant",
        version=settings.service_version,
        description=(
            "Permission-aware SOP knowledge assistant. Answers from controlled documents, cites "
            "doc_id, version and section, and never shows a document the caller may not read. "
            "All data is fictional (study RZ-SIM-001). Contract: contracts/onerayze.schema.json."
        ),
        # Document responses with the model fields (see Swagger UI).
        separate_input_output_schemas=False,
    )
    app.state.settings = settings
    app.state.store = store
    app.state.audit_log = audit_log
    app.state.ingest_service = IngestService(store, audit_log)

    register_exception_handlers(app)
    register_request_middleware(app)
    app.include_router(health.router, prefix=API_PREFIX)
    app.include_router(ask.router, prefix=API_PREFIX)
    app.include_router(documents.router, prefix=API_PREFIX)
    return app


app = create_app()  # what uvicorn imports: "app.main:app"
