"""Dependencies that FastAPI injects into endpoints (dependency injection).

An endpoint asks for what it needs, e.g. `engine: ChemistryEngine = Depends(get_engine)`,
and FastAPI supplies it. Tests can swap the real object for a fake one.
"""

from fastapi import Request

from app.chemistry.interface import ChemistryEngine


def get_engine(request: Request) -> ChemistryEngine:
    """The chemistry engine chosen at startup (see create_app)."""
    return request.app.state.engine  # type: ignore[no-any-return]
