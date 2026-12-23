"""StoryVoice Companion entry point: `python -m app.main`."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import __version__
from .api import capabilities, control, health, jobs, narration, pair, speech
from .config import EXTENSION_ORIGIN, HOST, Settings, get_settings
from .intelligence.narration_planner import create_plan
from .jobs.cache import clear_cache, reset_cache
from .jobs.manager import JobManager
from .logging_config import configure_logging
from .ollama_client import OllamaClient, OllamaError
from .schemas.requests import MAX_STORY_CHARS
from .security import BodyLimit, OriginGuard, load_or_create_token
from .speech.adapters.svara import SvaraAdapter
from .speech.voice_router import VoiceRouter

log = logging.getLogger(__name__)
# A JSON-escaped character takes at most 6 bytes.
MAX_BODY_BYTES = MAX_STORY_CHARS * 6 + 1000
# The page may only run its own files and talk to this server.
PAGE_HEADERS = {
    "Content-Security-Policy": "default-src 'self'; media-src 'self' blob:; object-src 'none'; "
                               "base-uri 'none'; frame-ancestors 'none'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
}


class PageFiles(StaticFiles):
    """The built web page, with browser security headers."""

    def file_response(self, *args, **kwargs):
        response = super().file_response(*args, **kwargs)
        response.headers.update(PAGE_HEADERS)
        return response


def create_app(settings: Settings | None = None, ollama: OllamaClient | None = None,
               voices: VoiceRouter | None = None, job_manager: JobManager | None = None) -> FastAPI:
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        configure_logging(settings.data_dir, settings.log_level)
        app.state.llm_lock = asyncio.Lock()
        app.state.busy_task = None
        app.state.auth_token = load_or_create_token(settings.data_dir)
        app.state.ollama = ollama or OllamaClient(settings.ollama_url)
        app.state.voices = voices or VoiceRouter(
            [SvaraAdapter(app.state.ollama, settings.speech_model, settings.decoder_path)])

        async def plan(text, on_progress, on_segments):
            return await create_plan(app.state.ollama, settings.llm_model, text,
                                     on_progress=on_progress, on_segments=on_segments)

        reset_cache(settings.cache_dir)
        app.state.jobs = job_manager or JobManager(
            app.state.voices, plan, app.state.llm_lock,
            cache_samples=settings.job_cache_minutes * 60 * 24_000, ttl_seconds=settings.job_ttl_minutes * 60,
            cache_dir=settings.cache_dir)
        await app.state.jobs.start()
        try:
            log.info("Ollama %s reachable", await app.state.ollama.version())
        except OllamaError as error:
            log.warning("Starting without Ollama: %s", error)
        log.info("Companion %s ready", __version__)
        yield
        await app.state.jobs.stop()
        clear_cache(settings.cache_dir)
        await app.state.ollama.aclose()
        log.info("Companion stopped")

    # Interactive docs are off: they load scripts from a CDN.
    app = FastAPI(title="GolpoVerse Companion", version=__version__, lifespan=lifespan,
                  docs_url=None, redoc_url=None, openapi_url=None)
    app.state.settings = settings
    app.state.pairing = pair.PairingDesk()
    app.include_router(health.router, prefix="/api/v1")
    app.include_router(capabilities.router, prefix="/api/v1")
    app.include_router(narration.router, prefix="/api/v1")
    app.include_router(speech.router, prefix="/api/v1")
    app.include_router(jobs.router, prefix="/api/v1")
    app.include_router(control.router, prefix="/api/v1")
    app.include_router(pair.router, prefix="/api/v1")
    if (settings.web_dir / "index.html").is_file():
        app.mount("/", PageFiles(directory=settings.web_dir, html=True), name="web")
    origins = settings.allowed_origins + [f"http://{name}:{settings.port}" for name in ("127.0.0.1", "localhost")]
    origins.append(EXTENSION_ORIGIN)
    # Added last runs first: Host check, Origin check, CORS, then the size limit.
    app.add_middleware(BodyLimit, max_bytes=MAX_BODY_BYTES)
    app.add_middleware(CORSMiddleware, allow_origins=origins,
                       allow_methods=["GET", "POST", "PATCH"], allow_headers=["Authorization", "Content-Type"],
                       expose_headers=["X-StoryVoice-Voice", "X-StoryVoice-Ignored"])
    app.add_middleware(OriginGuard, allowed_origins=origins)
    # An unexpected Host header means DNS rebinding.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])
    return app


def main() -> None:
    settings = get_settings()
    uvicorn.run(create_app(settings), host=HOST, port=settings.port, log_config=None, server_header=False)


if __name__ == "__main__":
    main()
