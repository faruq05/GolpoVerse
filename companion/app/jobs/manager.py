"""Background story jobs.

A job plans the story and speaks each line as soon as it is planned, so playback can start before
the whole story is done. Jobs run one at a time because there is one GPU. Their audio stays in
memory within a budget, so a refreshed page can pick the job up again. A restart clears them.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import time
import uuid
from pathlib import Path
from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from ..audio.processor import change_speed, trim_silence
from ..intelligence.segmenter import segment_text
from .cache import forget_job, save_line
from ..ollama_client import OllamaError
from ..schemas.narration import Character, NarrationPlan, NarrationSegment, StoryAnalysis
from ..speech.adapters.base import SpeechError, SpeechRequest
from ..speech.delivery import speaking_speed, voiced_emotion
from ..speech.text import speakable
from ..speech.voice_router import UnsupportedLanguage, VoiceRouter

log = logging.getLogger(__name__)

SEGMENT_ATTEMPTS = 3
FINISHED = frozenset({"completed", "failed", "cancelled"})
ProgressFn = Callable[[int, int], Awaitable[None]]
SegmentsFn = Callable[[list[NarrationSegment], StoryAnalysis], Awaitable[None]]
PlanFn = Callable[[str, ProgressFn, SegmentsFn], Awaitable[NarrationPlan]]


def gender_for(speaker: str, characters: Sequence[Character], narrator: str) -> str:
    """Characters speak in their own gender when the analysis knows it, else in the narrator's."""
    wanted = speaker.strip().casefold()
    if not wanted or wanted == "narrator":
        return narrator
    for character in characters:
        name = character.name.strip().casefold()
        # The planner may say "brother" where the analysis says "her brother".
        if name and character.gender != "unknown" and (name in wanted or wanted in name):
            return character.gender
    return narrator


def _to_pcm(audio: np.ndarray) -> np.ndarray:
    return (np.clip(audio, -1.0, 1.0) * 32767).astype(np.int16)


@dataclass
class Line:
    segment: NarrationSegment
    status: str = "waiting"  # waiting, generating, ready, failed, skipped
    reason: str = ""
    pcm: np.ndarray | None = None  # 16-bit mono; None once cleared from memory
    rate: int = 24_000


@dataclass
class Job:
    id: str
    text: str
    language: str
    gender: str
    status: str = "queued"  # queued, running, completed, failed, cancelled
    stage: str = "Waiting in the queue"
    done: int = 0
    total: int = 0
    error: str = ""
    analysis: StoryAnalysis | None = None
    warnings: list[str] = field(default_factory=list)
    lines: list[Line] = field(default_factory=list)
    updated: float = 0.0
    task: asyncio.Task[None] | None = None
    total_lines: int = 0  # lines the whole selection will make, known before planning starts
    words: int = 0


class JobManager:
    def __init__(self, voices: VoiceRouter, plan: PlanFn, lock: asyncio.Lock, cache_samples: int,
                 ttl_seconds: float, retry_delay: float = 1.0, clock: Callable[[], float] = time.monotonic,
                 cache_dir: Path | None = None) -> None:
        self.voices = voices
        self.cache_dir = cache_dir  # finished audio is also saved here while the Companion runs
        self.plan = plan
        self.lock = lock  # shared with the other LLM endpoints: one model call at a time
        self.cache_samples = cache_samples
        self.ttl = ttl_seconds
        self.retry_delay = retry_delay
        self.clock = clock
        self.jobs: dict[str, Job] = {}
        self._queue: asyncio.Queue[str] | None = None
        self._worker: asyncio.Task[None] | None = None

    async def start(self) -> None:
        self._queue = asyncio.Queue()
        self._worker = asyncio.create_task(self._run())

    async def stop(self) -> None:
        for job in self.jobs.values():
            if job.task is not None:
                job.task.cancel()
        if self._worker is not None:
            self._worker.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._worker

    def create(self, text: str, language: str, gender: str) -> Job:
        assert self._queue is not None, "start() must run first"
        self._evict()
        job = Job(id=uuid.uuid4().hex, text=text, language=language, gender=gender,
                  total_lines=len(segment_text(text)), words=len(text.split()))
        self._touch(job)
        self.jobs[job.id] = job
        self._queue.put_nowait(job.id)
        return job

    def get(self, job_id: str) -> Job | None:
        self._evict()
        return self.jobs.get(job_id)

    def cancel(self, job_id: str) -> bool:
        job = self.jobs.get(job_id)
        if job is None or job.status in FINISHED:
            return False
        if job.task is None:  # still queued: nothing to stop
            self._finish(job, "cancelled", "Cancelled")
        else:
            job.task.cancel()  # the worker records the outcome
        return True

    def cancel_all(self) -> int:
        return sum(self.cancel(job_id) for job_id in list(self.jobs))

    async def _run(self) -> None:
        assert self._queue is not None
        while True:
            job = self.jobs.get(await self._queue.get())
            if job is None or job.status != "queued":
                continue
            async with self.lock:
                if job.status != "queued":
                    continue
                job.status, job.stage = "running", "Reading the story"
                job.task = asyncio.create_task(self._process(job))
                await asyncio.wait({job.task})  # wait without propagating a cancel to the worker
            task, job.task = job.task, None
            assert task is not None
            if task.cancelled():
                self._finish(job, "cancelled", "Cancelled")
            elif task.exception() is not None:
                error = task.exception()
                log.error("Job %s failed: %s", job.id, error, exc_info=error)
                self._finish(job, "failed", "Failed", job.error or "Something went wrong. See the Companion log.")
            else:
                self._finish(job, "completed", "Finished")

    async def _process(self, job: Job) -> None:
        text, job.text = job.text, ""
        try:
            plan = await self.plan(text, self._progress(job), self._segments(job))
        except OllamaError:
            job.error = "The local language model is not available"
            raise
        job.analysis, job.warnings = plan.analysis, plan.warnings

    def _progress(self, job: Job) -> ProgressFn:
        async def progress(done: int, total: int) -> None:
            job.stage, job.done, job.total = "Reading the story", done, total
            self._touch(job)

        return progress

    def _segments(self, job: Job) -> SegmentsFn:
        async def segments(batch: list[NarrationSegment], analysis: StoryAnalysis) -> None:
            job.analysis = analysis
            job.lines.extend(Line(segment) for segment in batch)
            job.stage = "Speaking"
            self._touch(job)
            for line in job.lines:
                if line.status == "waiting":
                    await self._speak(job, line, analysis)
            job.stage = f"Planning lines ({len(job.lines)} so far)"
            self._touch(job)

        return segments

    async def _speak(self, job: Job, line: Line, analysis: StoryAnalysis) -> None:
        segment = line.segment
        spoken = segment.language if job.language == "auto" else job.language
        if spoken == "und":
            line.status = "skipped"
            line.reason = "Not Bangla or English. Choose a language to read it anyway."
            return
        if not speakable(segment.source_text, spoken):
            line.status, line.reason = "skipped", "Nothing to read aloud in this line"
            self._touch(job)
            return
        gender = gender_for(segment.speaker, analysis.characters, job.gender)
        emotion = voiced_emotion(segment.emotion, segment.intensity)
        speed = speaking_speed(segment.pace, segment.emotion, segment.intensity)
        line.status = "generating"
        self._touch(job)
        for attempt in range(1, SEGMENT_ATTEMPTS + 1):
            try:
                adapter = await self.voices.route(spoken)
                result = await adapter.synthesize(SpeechRequest(segment.source_text, spoken, gender, emotion))
            except UnsupportedLanguage as error:
                line.status, line.reason = "skipped", str(error)
                return
            except (SpeechError, OllamaError) as error:
                line.reason = str(error)
                log.warning("Line %s, attempt %d failed: %s", segment.segment_id, attempt, error)
                await asyncio.sleep(self.retry_delay * attempt)
                continue
            audio = trim_silence(result.audio, result.sample_rate)
            line.pcm = _to_pcm(change_speed(audio, result.sample_rate, speed))
            line.rate = result.sample_rate
            line.status, line.reason = "ready", ""
            self._touch(job)
            self._save(job, line)
            return
        line.status = "failed"
        self._touch(job)

    def _finish(self, job: Job, status: str, stage: str, error: str = "") -> None:
        job.status, job.stage = status, stage
        if error:
            job.error = error
        job.text = ""
        for line in job.lines:
            if line.status in ("waiting", "generating"):
                line.status, line.reason = "failed", "Stopped before this line was made"
        self._touch(job)

    def _save(self, job: Job, line: Line) -> None:
        if self.cache_dir is None or line.pcm is None:
            return
        index = next(i for i, candidate in enumerate(job.lines) if candidate is line)
        try:
            save_line(self.cache_dir, job.id, index, line.pcm, line.rate)
        except OSError as error:
            log.warning("Could not save line %d of job %s: %s", index, job.id, error)

    def _touch(self, job: Job) -> None:
        job.updated = self.clock()

    def _evict(self) -> None:
        """Forget finished jobs after the TTL, then clear the oldest audio above the memory budget."""
        now = self.clock()
        for job_id, job in list(self.jobs.items()):
            if job.status in FINISHED and now - job.updated > self.ttl:
                del self.jobs[job_id]
                if self.cache_dir is not None:
                    forget_job(self.cache_dir, job_id)
        held = sum(line.pcm.size for job in self.jobs.values() for line in job.lines if line.pcm is not None)
        for job in sorted((j for j in self.jobs.values() if j.status in FINISHED), key=lambda j: j.updated):
            for line in job.lines:
                if held <= self.cache_samples:
                    return
                if line.pcm is not None:
                    held -= line.pcm.size
                    line.pcm = None


def _line_view(job: Job, index: int, line: Line) -> dict[str, Any]:
    segment = line.segment
    playable = line.status == "ready" and line.pcm is not None
    return {
        "segment_id": segment.segment_id,
        "source_text": segment.source_text,
        "language": segment.language,
        "speaker": segment.speaker,
        "emotion": segment.emotion,
        "delivery": segment.delivery,
        "pause_before_ms": segment.pause_before_ms,
        "pause_after_ms": segment.pause_after_ms,
        "status": line.status,
        "reason": line.reason,
        "audio_url": f"/api/v1/jobs/{job.id}/lines/{index}/audio" if playable else None,
    }


def job_view(job: Job) -> dict[str, Any]:
    return {
        "id": job.id,
        "total_lines": job.total_lines,
        "words": job.words,
        "status": job.status,
        "stage": job.stage,
        "done": job.done,
        "total": job.total,
        "language": job.language,
        "gender": job.gender,
        "error": job.error,
        "warnings": job.warnings,
        "analysis": job.analysis.model_dump() if job.analysis else None,
        "lines": [_line_view(job, index, line) for index, line in enumerate(job.lines)],
    }
