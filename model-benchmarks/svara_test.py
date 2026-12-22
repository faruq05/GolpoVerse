"""Feasibility test for svara-TTS v1: Orpheus-style speech tokens from Ollama, decoded with SNAC.

Setup: `ollama create storyvoice-svara` from the svara-tts-v1 Q4_K_M GGUF, and the
hubertsiuzdak/snac_24khz files in ../.models/expressive/snac/.
Usage: python svara_test.py
"""

from __future__ import annotations

import json
import re
import time
import urllib.request
from pathlib import Path

import numpy as np
import torch
from snac import SNAC

from tts_benchmark import AUDIO, HERE, MODELS, write_wav

MODEL = "storyvoice-svara"
RATE = 24000


def generate(voice: str, text: str, seed: int = 1) -> tuple[list[int], dict]:
    prompt = f"<custom_token_3><|audio|>{voice}: {text}<custom_token_4><|eot_id|><custom_token_5><custom_token_1>"
    payload = {
        "model": MODEL, "prompt": prompt, "raw": True, "stream": False,
        "options": {"temperature": 0.75, "top_p": 0.9, "repeat_penalty": 1.1, "seed": seed,
                    "num_predict": 2048, "num_ctx": 4096, "stop": ["<custom_token_2>"]},
    }
    request = urllib.request.Request("http://127.0.0.1:11434/api/generate", data=json.dumps(payload).encode(),
                                     headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=900) as response:
        reply = json.load(response)
    return [int(n) for n in re.findall(r"<custom_token_(\d+)>", reply["response"])], reply


def to_codes(raw: list[int]) -> list[torch.Tensor]:
    """Seven tokens make one frame: 1 coarse, 2 middle and 4 fine SNAC codes."""
    codes: list[int] = []
    for number in raw:
        code = number - 10 - (len(codes) % 7) * 4096
        if 0 <= code < 4096:
            codes.append(code)
    frames = [codes[i:i + 7] for i in range(0, len(codes) - len(codes) % 7, 7)]
    if not frames:
        raise ValueError("no audio frames in model output")
    levels = [[f[0] for f in frames],
              [f[i] for f in frames for i in (1, 4)],
              [f[i] for f in frames for i in (2, 3, 5, 6)]]
    return [torch.tensor([level]) for level in levels]


LINES = [
    ("bn_neutral", "Bengali (Female)", "সকাল আটটায় ট্রেনটি স্টেশনে এসে থামল।", ""),
    ("bn_sad", "Bengali (Female)", "মায়ের পুরোনো চিঠিটা হাতে নিয়ে রিনা অনেকক্ষণ বসে রইল। অক্ষরগুলো ঝাপসা হয়ে আসছিল।", "<sad>"),
    ("bn_sad_male", "Bengali (Male)", "মায়ের পুরোনো চিঠিটা হাতে নিয়ে রিনা অনেকক্ষণ বসে রইল। অক্ষরগুলো ঝাপসা হয়ে আসছিল।", "<sad>"),
    ("bn_angry_male", "Bengali (Male)", "তুমি জানতে! সব জানতে, তবুও আমাকে কিছু বলোনি!", "<anger>"),
    ("bn_happy", "Bengali (Female)", "আমরা পেরেছি! পুরো চার বছরের বৃত্তি পেয়ে গেছি!", "<happy>"),
    ("en_sad", "English (Indian) (Female)", "I'm perfectly fine, she said, forcing a smile.", "<sad>"),
    ("en_angry_male", "English (Indian) (Male)", "You knew! You knew all along, and you let me walk into that room.", "<anger>"),
    ("en_fear", "English (Indian) (Female)", "She had locked every door herself. Slowly... the handle began to turn.", "<fear>"),
]


def main() -> None:
    decoder = SNAC.from_pretrained(str(MODELS / "expressive" / "snac"))  # torch.load defaults to weights_only
    rows = []
    for name, voice, text, tag in LINES:
        started = time.perf_counter()
        try:
            raw, reply = generate(voice, f"{text} {tag}".strip())
            with torch.inference_mode():
                audio = decoder.decode(to_codes(raw))[0, 0].numpy()
        except Exception as error:
            rows.append({"id": name, "error": f"{type(error).__name__}: {error}"})
            print(rows[-1], flush=True)
            continue
        took = time.perf_counter() - started
        seconds = len(audio) / RATE
        write_wav(AUDIO / f"svara_{name}.wav", np.asarray(audio), RATE)
        rows.append({"id": name, "voice": voice, "tag": tag, "audio_s": round(seconds, 2), "total_s": round(took, 2),
                     "rtf": round(took / seconds, 2), "tokens": len(raw), "done": reply.get("done_reason")})
        print(rows[-1], flush=True)
    (HERE / "results" / "tts_svara.json").write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
