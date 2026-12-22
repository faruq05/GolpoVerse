"""Listen to a narration plan using the Companion's own voice adapter.

Usage (Companion environment): python render_plan.py PLAN.json [female|male] [speed]
The second argument is the narrator's voice; characters use their own gender when the
analysis knows it. Set STORYVOICE_MODEL_DIR to the folder holding snac/.
"""

from __future__ import annotations

import asyncio
import json
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "companion"))

from app.audio.processor import change_speed, pause, to_wav, trim_silence  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.ollama_client import OllamaClient  # noqa: E402
from app.speech.adapters.base import SpeechRequest  # noqa: E402
from app.speech.delivery import speaking_speed, voiced_emotion  # noqa: E402
from app.speech.adapters.svara import SvaraAdapter  # noqa: E402


def gender_of(speaker: str, genders: dict[str, str], narrator: str) -> str:
    # The planner may say "brother" where the analysis says "her brother".
    speaker = speaker.casefold()
    found = next((g for name, g in genders.items() if speaker != "narrator" and (speaker in name or name in speaker)),
                 "unknown")
    return narrator if found == "unknown" else found


async def main(plan_path: str, narrator: str = "female", speed: str = "1.0") -> None:
    settings = get_settings()
    plan = json.loads(Path(plan_path).read_text(encoding="utf-8"))
    genders = {c["name"].casefold(): c["gender"] for c in plan["analysis"]["characters"]}
    client = OllamaClient(settings.ollama_url)
    adapter = SvaraAdapter(client, settings.speech_model, settings.decoder_path)
    pieces: list[np.ndarray] = []
    rate, factor = 24_000, float(speed)
    started = time.perf_counter()
    try:
        for segment in plan["segments"]:
            if segment["language"] == "und":
                print(f"skipped {segment['segment_id']}: unsupported language")
                continue
            gender = gender_of(segment["speaker"], genders, narrator)
            result = await adapter.synthesize(SpeechRequest(
                segment["source_text"], segment["language"], gender,
                voiced_emotion(segment["emotion"], segment["intensity"])))
            rate = result.sample_rate
            own = speaking_speed(segment["pace"], segment["emotion"], segment["intensity"])
            audio = change_speed(trim_silence(result.audio, rate), rate, factor * own)
            pieces += [pause(rate, segment["pause_before_ms"], factor), audio,
                       pause(rate, segment["pause_after_ms"], factor)]
            print(f"{segment['segment_id']} {result.voice} {segment['emotion']} {audio.size / rate:.1f}s", flush=True)
    finally:
        await client.aclose()
    story = np.concatenate(pieces)
    out = HERE / "results" / "audio" / f"story_{Path(plan_path).stem}_{factor:g}x.wav"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(to_wav(story, rate))
    print(f"{out.name}: {story.size / rate:.0f}s of audio in {time.perf_counter() - started:.0f}s")


if __name__ == "__main__":
    asyncio.run(main(*sys.argv[1:4]))
