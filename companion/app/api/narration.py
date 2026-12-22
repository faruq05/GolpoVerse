"""Story analysis and narration plan endpoints. Synchronous until jobs arrive in Phase 5."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator, Coroutine
from typing import Any, TypeVar

from fastapi import APIRouter, Depends, HTTPException, Request

from ..intelligence.context_manager import StoryContext
from ..intelligence.narration_planner import create_plan
from ..intelligence.segmenter import segment_text, split_sections
from ..intelligence.story_analyzer import analyse_section
from ..ollama_client import OllamaError
from ..schemas.narration import NarrationPlan, StoryAnalysis
from ..schemas.requests import StoryRequest
from ..security import require_token

log = logging.getLogger(__name__)
T = TypeVar("T")


async def one_at_a_time(request: Request) -> AsyncIterator[None]:
    """One GPU, one story: refuse rather than queue a second request."""
    lock: asyncio.Lock = request.app.state.llm_lock
    if lock.locked():
        raise HTTPException(429, "Another story is being processed", headers={"Retry-After": "30"})
    async with lock:
        yield


async def run_busy(request: Request, work: Coroutine[Any, Any, T]) -> T:
    """Run the work as its own task, so POST /api/v1/cancel can stop it."""
    task = asyncio.ensure_future(work)
    request.app.state.busy_task = task
    try:
        return await task
    except asyncio.CancelledError:
        if task.cancelled():
            raise HTTPException(409, "Cancelled") from None
        raise
    finally:
        if request.app.state.busy_task is task:
            request.app.state.busy_task = None


router = APIRouter(dependencies=[Depends(require_token), Depends(one_at_a_time)])


def _unavailable(error: OllamaError) -> HTTPException:
    log.warning("%s", error)
    return HTTPException(503, "The local language model is not available")


@router.post("/analysis", response_model=StoryAnalysis)
async def analysis(body: StoryRequest, request: Request) -> StoryAnalysis:
    async def work() -> StoryAnalysis:
        context = StoryContext()
        try:
            for section in split_sections(body.text, segment_text(body.text)):
                part = body.text[section[0].start:section[-1].end]
                if await analyse_section(request.app.state.ollama, request.app.state.settings.llm_model, part, context):
                    raise HTTPException(502, "The language model did not return a usable analysis")
        except OllamaError as error:
            raise _unavailable(error) from error
        return context.analysis

    return await run_busy(request, work())


@router.post("/plan", response_model=NarrationPlan)
async def plan(body: StoryRequest, request: Request) -> NarrationPlan:
    async def work() -> NarrationPlan:
        try:
            return await create_plan(request.app.state.ollama, request.app.state.settings.llm_model, body.text)
        except OllamaError as error:
            raise _unavailable(error) from error

    return await run_busy(request, work())
