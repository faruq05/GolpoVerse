"""StoryVoice Companion entry point: `python -m app.main`."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import __version__
from .api import capabilities, health, narration, speech
from .config import HOST, Settings, get_settings
from .logging_config import configure_logging
from .ollama_client import OllamaClient, OllamaError
from .schemas.requests import MAX_STORY_CHARS
from .security import BodyLimit, OriginGuard, load_or_create_token
from .speech.adapters.svara import SvaraAdapter
from .speech.voice_router import VoiceRouter

log = logging.getLogger(__name__)
# A JSON-escaped character takes at most 6 bytes.
MAX_BODY_BYTES = MAX_STORY_CHARS * 6 + 1000


def create_app(settings: Settings | None = None, ollama: OllamaClient | None = None,
               voices: VoiceRouter | None = None) -> FastAPI:
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        configure_logging(settings.data_dir, settings.log_level)
        app.state.llm_lock = asyncio.Lock()
        app.state.auth_token = load_or_create_token(settings.data_dir)
        app.state.ollama = ollama or OllamaClient(settings.ollama_url)
        app.state.voices = voices or VoiceRouter(
            [SvaraAdapter(app.state.ollama, settings.speech_model, settings.decoder_path)])
        try:
            log.info("Ollama %s reachable", await app.state.ollama.version())
        except OllamaError as error:
            log.warning("Starting without Ollama: %s", error)
        log.info("Companion %s ready", __version__)
        yield
        await app.state.ollama.aclose()
        log.info("Companion stopped")

    # Interactive docs are off: they load scripts from a CDN.
    app = FastAPI(title="StoryVoice Companion", version=__version__, lifespan=lifespan,
                  docs_url=None, redoc_url=None, openapi_url=None)
    app.state.settings = settings
    app.include_router(health.router, prefix="/api/v1")
    app.include_router(capabilities.router, prefix="/api/v1")
    app.include_router(narration.router, prefix="/api/v1")
    app.include_router(speech.router, prefix="/api/v1")
    # Added last runs first: Host check, Origin check, CORS, then the size limit.
    app.add_middleware(BodyLimit, max_bytes=MAX_BODY_BYTES)
    app.add_middleware(CORSMiddleware, allow_origins=settings.allowed_origins,
                       allow_methods=["GET", "POST", "PATCH"], allow_headers=["Authorization", "Content-Type"],
                       expose_headers=["X-StoryVoice-Voice", "X-StoryVoice-Ignored"])
    app.add_middleware(OriginGuard, allowed_origins=settings.allowed_origins)
    # An unexpected Host header means DNS rebinding.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])
    return app


def main() -> None:
    settings = get_settings()
    uvicorn.run(create_app(settings), host=HOST, port=settings.port, log_config=None, server_header=False)


if __name__ == "__main__":
    main()
