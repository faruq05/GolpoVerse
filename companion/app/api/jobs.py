"""Background story jobs: start one, poll it, cancel it, and fetch the audio of each line."""

from __future__ import annotations

from typing import Any, Literal

import numpy as np
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field, field_validator

from ..audio.processor import to_wav
from ..jobs.manager import Job, job_view
from ..schemas.requests import MAX_STORY_CHARS
from ..security import require_token

# The page polls the job view for progress; there is no push channel yet.
router = APIRouter(dependencies=[Depends(require_token)])


class JobBody(BaseModel):
    text: str = Field(min_length=1, max_length=MAX_STORY_CHARS)
    language: Literal["auto", "bn", "en"] = "auto"
    gender: Literal["female", "male"] = "female"

    @field_validator("text")
    @classmethod
    def not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("text is blank")
        return value


def _job(request: Request, job_id: str) -> Job:
    job = request.app.state.jobs.get(job_id)
    if job is None:
        raise HTTPException(404, "No such job. It may have expired, or the Companion was restarted.")
    return job


@router.post("/jobs", status_code=202)
async def create_job(body: JobBody, request: Request) -> dict[str, Any]:
    return job_view(request.app.state.jobs.create(body.text, body.language, body.gender))


@router.get("/jobs/{job_id}")
async def read_job(job_id: str, request: Request) -> dict[str, Any]:
    return job_view(_job(request, job_id))


@router.post("/jobs/{job_id}/cancel")
async def cancel_job(job_id: str, request: Request) -> dict[str, Any]:
    _job(request, job_id)
    request.app.state.jobs.cancel(job_id)
    return job_view(_job(request, job_id))


@router.get("/jobs/{job_id}/lines/{index}/audio", response_class=Response,
            responses={200: {"content": {"audio/wav": {}}}})
async def line_audio(job_id: str, index: int, request: Request) -> Response:
    job = _job(request, job_id)
    if not 0 <= index < len(job.lines):
        raise HTTPException(404, "No such line")
    line = job.lines[index]
    if line.status != "ready":
        raise HTTPException(404, "This line has no audio")
    if line.pcm is None:
        raise HTTPException(410, "The audio was cleared from memory. Analyze the story again.")
    return Response(to_wav(line.pcm.astype(np.float32) / 32767.0, line.rate), media_type="audio/wav")
