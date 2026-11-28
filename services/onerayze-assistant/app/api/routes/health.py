from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from app.api.envelope import success_response

router = APIRouter(tags=["health"])


@router.get("/health")
def health(request: Request) -> JSONResponse:
    """Liveness check. Open access, no token needed (proposed in the permission matrix)."""
    return success_response(request, {"status": "ok"})
