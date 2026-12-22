"""Listen to a narration plan with svara-TTS. An evaluation tool; the real adapter is Phase 3.

Usage: python render_plan.py ../docs/samples/plan_en.json [female|male]
The second argument is the narrator's voice. Characters use their own gender when the
analysis knows it. svara has no pace, intensity or emphasis control, so those are ignored.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np
import torch
from snac import SNAC

from svara_test import RATE, generate, to_codes
from tts_benchmark import AUDIO, MODELS, write_wav

TAGS = {"happy": "<happy>", "excited": "<happy>", "sad": "<sad>", "anger": "<anger>", "fear": "<fear>"}


def voice_for(segment: dict, genders: dict[str, str], narrator: str) -> str:
    # The planner may say "brother" where the analysis says "her brother".
    speaker = segment["speaker"].casefold()
    gender = next((g for name, g in genders.items() if speaker != "narrator" and (speaker in name or name in speaker)),
                  "unknown")
    gender = narrator if gender == "unknown" else gender
    language = "English (Indian)" if segment["language"] == "en" else "Bengali"
    return f"{language} ({gender.title()})"


def speak(decoder: SNAC, voice: str, text: str) -> np.ndarray:
    """svara sometimes drags or repeats. Retry with another seed if far too long for the text."""
    limit = 3.0 + len(text) / 8  # seconds; normal speech is about 12 to 15 characters a second
    takes: list[np.ndarray] = []
    for seed in (1, 2, 3):
        raw, _ = generate(voice, text, seed)
        with torch.inference_mode():
            takes.append(decoder.decode(to_codes(raw))[0, 0].numpy())
        if len(takes[-1]) / RATE <= limit:
            return takes[-1]
        print(f"  take {seed} too long ({len(takes[-1]) / RATE:.1f}s), retrying", flush=True)
    return min(takes, key=len)


def main(plan_path: str, narrator: str = "female") -> None:
    plan = json.loads(Path(plan_path).read_text(encoding="utf-8"))
    genders = {c["name"].casefold(): c["gender"] for c in plan["analysis"]["characters"]}
    decoder = SNAC.from_pretrained(str(MODELS / "expressive" / "snac"))
    pieces: list[np.ndarray] = []
    started = time.perf_counter()
    for segment in plan["segments"]:
        if segment["language"] == "und":
            print(f"skipped {segment['segment_id']}: unsupported language")
            continue
        voice = voice_for(segment, genders, narrator)
        text = f"{segment['source_text']} {TAGS.get(segment['emotion'], '')}".strip()
        audio = speak(decoder, voice, text)
        for part in (np.zeros(RATE * segment["pause_before_ms"] // 1000, dtype=np.float32), audio,
                     np.zeros(RATE * segment["pause_after_ms"] // 1000, dtype=np.float32)):
            pieces.append(part)
        print(f"{segment['segment_id']} {voice} {segment['emotion']} {len(audio) / RATE:.1f}s", flush=True)
    story = np.concatenate(pieces)
    out = AUDIO / f"story_{Path(plan_path).stem}.wav"
    write_wav(out, story, RATE)
    print(f"{out.name}: {len(story) / RATE:.0f}s of audio in {time.perf_counter() - started:.0f}s")


if __name__ == "__main__":
    main(*sys.argv[1:3])
