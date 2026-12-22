"""Benchmark local TTS candidates. One engine per process, so memory figures are isolated.

Usage: python tts_benchmark.py {tiny-swara|piper-bn|mms-ben|kokoro}

Model files are read from ../.models (git-ignored). Audio and metrics go to
results/audio/ (git-ignored) and results/tts_<engine>.json.
"""

from __future__ import annotations

import json
import os
import sys
import time
import wave
from collections.abc import Callable
from pathlib import Path

import numpy as np
import psutil

HERE = Path(__file__).resolve().parent
MODELS = Path(os.environ.get("STORYVOICE_MODEL_DIR", HERE.parent / ".models"))
AUDIO = HERE / "results" / "audio"

Synth = Callable[[str], tuple[np.ndarray, int]]


def load_tiny_swara() -> Synth:
    espeak = next((MODELS / "espeak").rglob("espeak-ng.exe"), None)
    if espeak:
        os.environ["PATH"] = f"{espeak.parent}{os.pathsep}{os.environ['PATH']}"
        os.environ.setdefault("ESPEAK_DATA_PATH", str(espeak.parent / "espeak-ng-data"))
    os.environ.setdefault("PYTHONUTF8", "1")
    sys.path.insert(0, str(MODELS / "tiny-swara"))
    from inference import SAMPLE_RATE, TinySwara

    tts = TinySwara(voice="BF")
    return lambda text: (tts.synthesize(text), SAMPLE_RATE)


def load_piper_bn() -> Synth:
    from piper import PiperVoice

    voice = PiperVoice.load(MODELS / "piper" / "bn_BD-google-medium.onnx")

    def synth(text: str) -> tuple[np.ndarray, int]:
        chunks = list(voice.synthesize(text))
        return np.concatenate([c.audio_float_array for c in chunks]), chunks[0].sample_rate

    return synth


def load_mms_ben() -> Synth:
    os.environ.setdefault("HF_HOME", str(MODELS / "hf"))
    import torch
    from transformers import AutoTokenizer, VitsModel

    name = "facebook/mms-tts-ben"
    tokenizer = AutoTokenizer.from_pretrained(name)
    model = VitsModel.from_pretrained(name).eval()

    def synth(text: str) -> tuple[np.ndarray, int]:
        torch.manual_seed(0)
        with torch.inference_mode():
            audio = model(**tokenizer(text, return_tensors="pt")).waveform[0].numpy()
        return audio, model.config.sampling_rate

    return synth


def load_kokoro() -> Synth:
    from kokoro_onnx import Kokoro

    tts = Kokoro(str(MODELS / "kokoro" / "kokoro-v1.0.onnx"), str(MODELS / "kokoro" / "voices-v1.0.bin"))
    return lambda text: tts.create(text, voice="af_heart", speed=1.0, lang="en-us")


ENGINES: dict[str, tuple[Callable[[], Synth], set[str]]] = {
    "tiny-swara": (load_tiny_swara, {"bn", "mixed"}),
    "piper-bn": (load_piper_bn, {"bn", "mixed"}),
    "mms-ben": (load_mms_ben, {"bn", "mixed"}),
    "kokoro": (load_kokoro, {"en", "mixed"}),
}


def write_wav(path: Path, audio: np.ndarray, rate: int) -> None:
    pcm = (np.clip(audio, -1.0, 1.0) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        handle.writeframes(pcm.tobytes())


def main(engine: str) -> None:
    loader, languages = ENGINES[engine]
    corpus = json.loads((HERE / "test-corpus" / "corpus.json").read_text(encoding="utf-8"))
    passages = [p for p in corpus["passages"] if p["language"] in languages]
    process = psutil.Process()
    baseline_mb = process.memory_info().rss / 2**20

    started = time.perf_counter()
    synth = loader()
    load_s = time.perf_counter() - started

    AUDIO.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, object]] = []
    for passage in passages:
        started = time.perf_counter()
        try:
            audio, rate = synth(passage["text"])
        except Exception as error:  # a failed passage is a result, not a crash
            rows.append({"id": passage["id"], "error": f"{type(error).__name__}: {error}"})
            continue
        took = time.perf_counter() - started
        seconds = len(audio) / rate
        write_wav(AUDIO / f"{engine}_{passage['id']}.wav", audio, rate)
        rows.append({"id": passage["id"], "audio_s": round(seconds, 2), "synth_s": round(took, 3),
                     "rtf": round(took / seconds, 3), "sample_rate": rate})

    memory = process.memory_info()
    result = {
        "engine": engine,
        "device": "cpu",
        "load_s": round(load_s, 2),
        "rss_mb": round(memory.rss / 2**20 - baseline_mb),
        "peak_working_set_mb": round(getattr(memory, "peak_wset", memory.rss) / 2**20),
        "passages": rows,
    }
    (HERE / "results" / f"tts_{engine}.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1])
