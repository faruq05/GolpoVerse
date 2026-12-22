from fastapi import APIRouter

from .. import __version__
from ..schemas.responses import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    """Liveness only. Unauthenticated, so it reveals nothing about the machine."""
    return HealthResponse(version=__version__)
