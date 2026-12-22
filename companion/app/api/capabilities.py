import logging

from fastapi import APIRouter, Depends, Request

from ..audio.processor import MAX_SPEED, MIN_SPEED
from ..ollama_client import OllamaClient, OllamaError, has_model
from ..schemas.responses import CapabilitiesResponse, OllamaStatus, SpeechEngine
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
    engines = []
    for adapter in request.app.state.voices.adapters:
        problem = await adapter.problem()
        engines.append(SpeechEngine(
            name=adapter.name, ready=problem is None, problem=problem, languages=sorted(adapter.languages),
            genders=list(adapter.genders), emotions=list(adapter.emotions),
        ))
    return CapabilitiesResponse(
        ollama=ollama, target_languages=["bn", "en"], story_analysis=ollama.configured_model_available,
        speech_engines=engines, speed_range=(MIN_SPEED, MAX_SPEED),
    )
