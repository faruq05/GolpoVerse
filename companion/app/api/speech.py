"""Speak one short line. Whole stories become background jobs in Phase 5."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, HTTPException, Request, Response

from ..audio.processor import change_speed, to_wav, trim_silence
from ..ollama_client import OllamaError
from ..schemas.requests import SpeechBody
from ..security import require_token
from ..speech.adapters.base import SpeechError, SpeechRequest
from ..speech.language_detector import ScriptAndLangidDetector
from ..speech.voice_router import UnsupportedLanguage
from .narration import one_at_a_time, run_busy

router = APIRouter(dependencies=[Depends(require_token), Depends(one_at_a_time)])
log = logging.getLogger(__name__)


@router.post("/speech", response_class=Response, responses={200: {"content": {"audio/wav": {}}}})
async def speech(body: SpeechBody, request: Request) -> Response:
    language = body.language
    if language == "auto":
        language = ScriptAndLangidDetector().detect(body.text).language
    try:
        adapter = await request.app.state.voices.route(language)
        result = await run_busy(request, adapter.synthesize(SpeechRequest(body.text, language, body.gender, body.emotion)))
    except UnsupportedLanguage as error:
        raise HTTPException(422, str(error)) from error
    except (SpeechError, OllamaError) as error:
        log.warning("Speech failed: %s", error)
        raise HTTPException(503, f"Speech is not available: {error}") from error
    audio = change_speed(trim_silence(result.audio, result.sample_rate), result.sample_rate, body.speed)
    headers = {"X-StoryVoice-Voice": result.voice, "X-StoryVoice-Ignored": ",".join(result.ignored)}
    return Response(to_wav(audio, result.sample_rate), media_type="audio/wav", headers=headers)
