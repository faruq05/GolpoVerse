"""Run the Phase 2 planner on the real local model.

Writes docs/samples/plan_*.json for the two test stories and results/plan_corpus.json,
a coarse emotion check over the test corpus (read the output before trusting the score).
Run with the Companion environment: companion\\.venv\\Scripts\\python plan_samples.py
"""

from __future__ import annotations

import asyncio
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "companion"))

from app.config import get_settings  # noqa: E402
from app.intelligence.narration_planner import create_plan  # noqa: E402
from app.ollama_client import OllamaClient  # noqa: E402

# Planner emotions that count as a hit for the loose words used in the corpus.
FAMILIES = {
    "neutral": {"neutral", "calm"},
    "sad": {"sadness", "nostalgia", "grief", "longing", "resignation", "concealment", "restrained"},
    "happy": {"joy", "relief", "elation"},
    "excited": {"excitement", "joy", "elation"},
    "anger": {"anger", "rage", "betrayal", "frustration", "annoyance"},
    "fear": {"fear", "suspense", "tension", "anxiety"},
    "tense": {"suspense", "tension", "anxiety", "fear", "concern", "anticipation"},
    "sarcastic": {"sarcasm", "irony"},
    "tender": {"concern", "hope", "longing"},
}


async def main() -> None:
    settings = get_settings()
    client = OllamaClient(settings.ollama_url)
    samples = ROOT / "docs" / "samples"
    samples.mkdir(parents=True, exist_ok=True)
    try:
        for name in ("bn", "en"):
            text = (HERE / "test-corpus" / f"story_{name}.txt").read_text(encoding="utf-8").strip()
            started = time.perf_counter()
            plan = await create_plan(client, settings.llm_model, text)
            print(f"story_{name}: {time.perf_counter() - started:.0f}s, warnings={plan.warnings}")
            for s in plan.segments:
                print(f"  {s.emotion:9} {s.intensity:.1f} {s.speaker}: {s.source_text}")
            (samples / f"plan_{name}.json").write_text(plan.model_dump_json(indent=2), encoding="utf-8")

        rows = []
        corpus = json.loads((HERE / "test-corpus" / "corpus.json").read_text(encoding="utf-8"))["passages"]
        for passage in corpus:
            plan = await create_plan(client, settings.llm_model, passage["text"])
            emotions = [s.emotion for s in plan.segments]
            hit = any(FAMILIES[e] & set(passage["expected_emotion"]) for e in emotions)
            rows.append({"id": passage["id"], "emotions": emotions, "hit": hit,
                         "language": plan.language, "language_ok": plan.language == passage["language"]})
            print(rows[-1])
        (HERE / "results" / "plan_corpus.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")
        print(f"emotion hits {sum(r['hit'] for r in rows)}/{len(rows)}")
    finally:
        await client.aclose()


if __name__ == "__main__":
    asyncio.run(main())
