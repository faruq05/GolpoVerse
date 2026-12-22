import logging

from fastapi import APIRouter, Depends, Request

from ..ollama_client import OllamaClient, OllamaError, has_model
from ..schemas.responses import CapabilitiesResponse, OllamaStatus
from ..security import require_token

router = APIRouter(dependencies=[Depends(require_token)])
log = logging.getLogger(__name__)


@router.get("/capabilities", response_model=CapabilitiesResponse)
async def capabilities(request: Request) -> CapabilitiesResponse:
    client: OllamaClient = request.app.state.ollama
    model: str = request.app.state.settings.llm_model
    try:
        version = await client.version()
        installed = await client.list_models()
        ollama = OllamaStatus(
            reachable=True,
            version=version,
            models=installed,
            configured_model=model,
            configured_model_available=has_model(installed, model),
        )
    except OllamaError as error:
        log.warning("%s", error)
        ollama = OllamaStatus(reachable=False, configured_model=model)
    # Report only what exists: speech engines arrive in Phase 3.
    return CapabilitiesResponse(ollama=ollama, target_languages=["bn", "en"], story_analysis=ollama.configured_model_available, speech_engines=[])
