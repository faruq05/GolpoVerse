"""Benchmark local Ollama models on structured story analysis (stdlib only).

Usage: python llm_benchmark.py MODEL [MODEL ...]

Talks only to the Ollama server on 127.0.0.1. Results are written to
results/llm_<model>.json. The emotion match is a coarse keyword check for
shortlisting models, not a quality score; read the outputs before judging.
"""

from __future__ import annotations

import json
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
OLLAMA = "http://127.0.0.1:11434"

SCHEMA = {
    "type": "object",
    "properties": {
        "language": {"type": "string", "enum": ["bn", "en", "mixed"]},
        "emotion": {"type": "string"},
        "delivery": {"type": "string"},
        "reasoning": {"type": "string"},
    },
    "required": ["language", "emotion", "delivery", "reasoning"],
}

SYSTEM = (
    "You analyse a story passage so it can be narrated aloud. Do not rewrite or translate it. "
    "Return JSON. language is bn (Bengali), en (English) or mixed. "
    "emotion is one or two English words for how it should sound, or neutral. "
    "delivery is a short English phrase. reasoning is one English sentence."
)


def call(path: str, payload: dict | None = None, timeout: float = 600) -> dict:
    data = None if payload is None else json.dumps(payload).encode()
    request = urllib.request.Request(OLLAMA + path, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.load(response)


def main(model: str) -> None:
    passages = json.loads((HERE / "test-corpus" / "corpus.json").read_text(encoding="utf-8"))["passages"]
    call("/api/generate", {"model": model, "keep_alive": 0})  # unload, so the first call is a cold start
    time.sleep(3)
    supports_thinking = "thinking" in call("/api/show", {"model": model}).get("capabilities", [])

    rows = []
    for passage in passages:
        payload = {
            "model": model,
            "stream": False,
            "format": SCHEMA,
            "options": {"temperature": 0, "seed": 1, "num_ctx": 4096, "num_predict": 300},
            "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": passage["text"]}],
        }
        if supports_thinking:
            payload["think"] = False
        started = time.perf_counter()
        reply = call("/api/chat", payload)
        took = time.perf_counter() - started
        try:
            output = json.loads(reply["message"]["content"])
            emotion = str(output["emotion"]).lower()
            row = {
                "id": passage["id"],
                "valid_json": True,
                "language_ok": output["language"] == passage["language"],
                "emotion_match": any(word in emotion for word in passage["expected_emotion"]),
                "output": output,
            }
        except (json.JSONDecodeError, KeyError, TypeError):
            row = {"id": passage["id"], "valid_json": False, "raw": reply["message"]["content"][:500]}
        row["seconds"] = round(took, 2)
        row["load_s"] = round(reply.get("load_duration", 0) / 1e9, 2)
        if reply.get("eval_duration"):
            row["tokens_per_s"] = round(reply["eval_count"] / (reply["eval_duration"] / 1e9), 1)
        rows.append(row)
        print(passage["id"], row.get("output", row.get("raw")), row["seconds"], flush=True)

    loaded = next((m for m in call("/api/ps")["models"] if m["name"] == model), {})
    warm = rows[1:]
    speeds = [r["tokens_per_s"] for r in warm if "tokens_per_s" in r]
    summary = {
        "model": model,
        "cold_first_reply_s": rows[0]["seconds"],
        "cold_load_s": rows[0]["load_s"],
        "warm_mean_reply_s": round(sum(r["seconds"] for r in warm) / len(warm), 2),
        "warm_mean_tokens_per_s": round(sum(speeds) / len(speeds), 1) if speeds else None,
        "loaded_size_gb": round(loaded.get("size", 0) / 1e9, 2),
        "vram_gb": round(loaded.get("size_vram", 0) / 1e9, 2),
        "valid_json": sum(r["valid_json"] for r in rows),
        "language_ok": sum(r.get("language_ok", False) for r in rows),
        "emotion_match": sum(r.get("emotion_match", False) for r in rows),
        "total": len(rows),
    }
    name = model.replace(":", "_").replace("/", "_")
    (HERE / "results" / f"llm_{name}.json").write_text(
        json.dumps({"summary": summary, "passages": rows}, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary))
    call("/api/generate", {"model": model, "keep_alive": 0})


if __name__ == "__main__":
    for name in sys.argv[1:]:
        main(name)
