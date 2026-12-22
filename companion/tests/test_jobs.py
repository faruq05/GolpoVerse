import asyncio
import time

import httpx
import numpy as np
from fastapi.testclient import TestClient

from app.config import Settings
from app.jobs.manager import FINISHED, JobManager, gender_for
from app.main import create_app
from app.ollama_client import OllamaClient
from app.schemas.narration import Character, NarrationPlan, NarrationSegment, StoryAnalysis
from app.speech.adapters.base import SpeechError, SpeechResult
from app.speech.voice_router import VoiceRouter
from conftest import fake_ollama


def seg(i, text, language="en", speaker="narrator"):
    return NarrationSegment(
        segment_id=f"seg_{i:04d}", source_text=text, start=0, end=len(text), paragraph=0, language=language,
        language_confidence=1.0, speaker=speaker, emotion="neutral", subtext="", delivery="", pace="normal",
        intensity=0.3, emphasis=[], pause_before_ms=0, pause_after_ms=300, confidence=0.9,
    )


class FakeVoice:
    name = "fake"
    languages = frozenset({"bn", "en", "mixed"})
    genders = ("female", "male")
    emotions = ()

    def __init__(self, fail_on=()):
        self.fail_on = set(fail_on)

    async def problem(self):
        return None

    async def synthesize(self, request):
        if request.text in self.fail_on:
            raise SpeechError("voice broke")
        return SpeechResult(np.full(2400, 0.5, dtype=np.float32), 24_000, "fake")


def planner_for(batches, gate=None):
    async def plan(text, on_progress, on_segments):
        analysis = StoryAnalysis(characters=[Character(name="Mara", gender="female")])
        planned = []
        for number, batch in enumerate(batches, 1):
            await on_progress(number, len(batches))
            if gate is not None:
                await gate.wait()
            await on_segments(batch, analysis)
            planned.extend(batch)
        return NarrationPlan(language="en", analysis=analysis, segments=planned, model="fake")

    return plan


async def wait_for(manager, job_id, statuses, timeout=5.0):
    deadline = time.monotonic() + timeout
    while True:
        job = manager.get(job_id)
        if job.status in statuses:
            return job
        if time.monotonic() > deadline:
            raise AssertionError(f"still {job.status}")
        await asyncio.sleep(0.01)


def manager_with(plan, voice=None, cache_samples=10**6):
    return JobManager(VoiceRouter([voice or FakeVoice()]), plan, asyncio.Lock(),
                      cache_samples=cache_samples, ttl_seconds=600, retry_delay=0)


def test_lines_are_spoken_and_one_failed_line_does_not_stop_the_job():
    async def scenario():
        manager = manager_with(planner_for([[seg(0, "Hello."), seg(1, "broken"), seg(2, "Bye.")]]),
                               FakeVoice(fail_on={"broken"}))
        await manager.start()
        job = manager.create("story", "auto", "female")
        done = await wait_for(manager, job.id, FINISHED)
        await manager.stop()
        return done

    job = asyncio.run(scenario())
    assert job.status == "completed"
    assert [line.status for line in job.lines] == ["ready", "failed", "ready"]
    assert job.lines[1].reason == "voice broke"


def test_cancel_stops_a_running_job_and_a_queued_one_never_starts():
    async def scenario():
        gate = asyncio.Event()
        manager = manager_with(planner_for([[seg(0, "Hi.")]], gate=gate))
        await manager.start()
        first = manager.create("one", "auto", "female")
        second = manager.create("two", "auto", "female")
        await wait_for(manager, first.id, {"running"})
        assert manager.cancel(second.id)
        assert manager.get(second.id).status == "cancelled"
        assert manager.cancel(first.id)
        done = await wait_for(manager, first.id, FINISHED)
        await manager.stop()
        return done, manager.get(second.id)

    first, second = asyncio.run(scenario())
    assert first.status == "cancelled"
    assert second.lines == [] and second.status == "cancelled"


def test_old_audio_is_cleared_to_stay_within_the_memory_budget():
    async def scenario():
        # One job's two lines fit exactly in the budget, so the second job pushes the first out.
        manager = manager_with(planner_for([[seg(0, "a."), seg(1, "b.")]]), cache_samples=4800)
        await manager.start()
        first = manager.create("one", "en", "female")
        await wait_for(manager, first.id, FINISHED)
        second = manager.create("two", "en", "female")
        await wait_for(manager, second.id, FINISHED)
        await manager.stop()
        return first, second

    first, second = asyncio.run(scenario())
    assert all(line.pcm is None for line in first.lines)
    assert all(line.pcm is not None for line in second.lines)


def test_characters_speak_in_their_own_voice():
    characters = [Character(name="her brother", gender="male"), Character(name="Rina", gender="unknown")]
    assert gender_for("brother", characters, "female") == "male"
    assert gender_for("Rina", characters, "male") == "male"
    assert gender_for("narrator", characters, "male") == "male"


def test_http_job_flow(tmp_path):
    settings = Settings(data_dir=tmp_path, ollama_url="http://127.0.0.1:9")
    ollama = OllamaClient(settings.ollama_url, transport=httpx.MockTransport(fake_ollama))
    voices = VoiceRouter([FakeVoice()])
    manager = manager_with(planner_for([[seg(0, "Hello."), seg(1, "Bye.")]]))
    app = create_app(settings, ollama, voices, manager)
    with TestClient(app, base_url="http://127.0.0.1:8765") as client:
        token = (tmp_path / "auth_token").read_text()
        headers = {"Authorization": f"Bearer {token}"}
        created = client.post("/api/v1/jobs", json={"text": "Hello. Bye.", "language": "en"}, headers=headers)
        assert created.status_code == 202
        job_id = created.json()["id"]
        deadline = time.monotonic() + 5
        view = client.get(f"/api/v1/jobs/{job_id}", headers=headers).json()
        while view["status"] not in FINISHED and time.monotonic() < deadline:
            time.sleep(0.02)
            view = client.get(f"/api/v1/jobs/{job_id}", headers=headers).json()
        assert view["status"] == "completed"
        assert [line["status"] for line in view["lines"]] == ["ready", "ready"]
        audio = client.get(view["lines"][0]["audio_url"], headers=headers)
        assert audio.status_code == 200 and audio.headers["content-type"] == "audio/wav"
        assert client.get(f"/api/v1/jobs/{job_id}/lines/9/audio", headers=headers).status_code == 404
        assert client.get("/api/v1/jobs/nope", headers=headers).status_code == 404
        assert client.post("/api/v1/jobs", json={"text": "   "}, headers=headers).status_code == 422
        assert client.post("/api/v1/jobs", json={"text": "x"}).status_code == 401


def test_selection_size_is_known_before_planning_starts():
    from app.intelligence.segmenter import segment_text
    from app.jobs.manager import job_view

    text = "One sentence here.\n\nAnother one follows.\n\nAnd a third."

    async def scenario():
        manager = manager_with(planner_for([[seg(0, "One sentence here.")]]))
        await manager.start()
        try:
            job = manager.create(text, "en", "female")
            view = job_view(job)
            assert view["total_lines"] == len(segment_text(text)) == 3
            assert view["words"] == len(text.split())
            await wait_for(manager, job.id, FINISHED)
        finally:
            await manager.stop()

    asyncio.run(scenario())
