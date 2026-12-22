"""svara-TTS v1: Ollama generates speech tokens, the SNAC decoder turns them into audio."""

from __future__ import annotations

import asyncio
import logging
import re
from pathlib import Path
from typing import Any, Protocol

import numpy as np

from ...ollama_client import OllamaClient, OllamaError, has_model
from ..text import speakable
from ..model_files import DECODER_SHA256, matches
from .base import SpeechError, SpeechRequest, SpeechResult

log = logging.getLogger(__name__)

SAMPLE_RATE = 24_000
_TOKEN = re.compile(r"<custom_token_(\d+)>")
# The model has tags for these four only.
TAGS = {"happy": "<happy>", "excited": "<happy>", "sad": "<sad>", "anger": "<anger>", "fear": "<fear>"}
VOICE_LANGUAGES = {"bn": "Bengali", "mixed": "Bengali", "en": "English (Indian)"}


class Decoder(Protocol):
    def decode(self, levels: list[np.ndarray]) -> np.ndarray: ...


class SnacDecoder:
    """ONNX SNAC decoder. Uses the GPU through DirectML when it can, else the CPU."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self._session: Any = None

    def decode(self, levels: list[np.ndarray]) -> np.ndarray:
        if self._session is None:
            import onnxruntime as ort

            wanted = [p for p in ("DmlExecutionProvider", "CPUExecutionProvider") if p in ort.get_available_providers()]
            options = ort.SessionOptions()
            options.enable_mem_pattern = False  # required by DirectML
            self._session = ort.InferenceSession(str(self.path), options, providers=wanted)
            log.info("Audio decoder on %s", self._session.get_providers()[0])
        feeds = {item.name: level for item, level in zip(self._session.get_inputs(), levels)}
        return np.asarray(self._session.run(None, feeds)[0], dtype=np.float32).reshape(-1)


def to_levels(reply: str) -> list[np.ndarray]:
    """Seven tokens make one frame: 1 coarse, 2 middle and 4 fine SNAC codes."""
    codes: list[int] = []
    for number in _TOKEN.findall(reply):
        code = int(number) - 10 - (len(codes) % 7) * 4096
        if 0 <= code < 4096:
            codes.append(code)
    frames = [codes[i:i + 7] for i in range(0, len(codes) - len(codes) % 7, 7)]
    if not frames:
        raise SpeechError("The speech model returned no audio")
    layout = ((0,), (1, 4), (2, 3, 5, 6))
    return [np.array([[frame[i] for frame in frames for i in slots]], dtype=np.int64) for slots in layout]


class SvaraAdapter:
    name = "svara-tts-v1"
    languages = frozenset(VOICE_LANGUAGES)
    genders = ("female", "male")
    emotions = tuple(TAGS)

    def __init__(self, ollama: OllamaClient, model: str, decoder_path: Path,
                 decoder: Decoder | None = None, decoder_sha256: str | None = DECODER_SHA256) -> None:
        self.ollama = ollama
        self.model = model
        self.decoder_path = decoder_path
        self.decoder_sha256 = decoder_sha256  # None skips the check, for tests with a stand-in decoder
        self.decoder = decoder or SnacDecoder(decoder_path)

    async def problem(self) -> str | None:
        if not self.decoder_path.is_file():
            return "audio decoder file is missing (run scripts\\setup-speech.ps1)"
        if self.decoder_sha256 and not matches(self.decoder_path, self.decoder_sha256):
            return "audio decoder file is damaged or changed (run scripts\\setup-speech.ps1 again)"
        try:
            if not has_model(await self.ollama.list_models(), self.model):
                return f"Ollama model {self.model} is missing (run scripts\\setup-speech.ps1)"
        except OllamaError:
            return "Ollama is not running"
        return None

    async def synthesize(self, request: SpeechRequest) -> SpeechResult:
        voice = f"{VOICE_LANGUAGES[request.language]} ({request.gender.title()})"
        tag = TAGS.get(request.emotion, "")
        spoken = speakable(request.text, request.language)
        if not spoken:
            raise SpeechError("There is nothing to read aloud in this line")
        text = f"{spoken} {tag}".strip()
        prompt = f"<custom_token_3><|audio|>{voice}: {text}<custom_token_4><|eot_id|><custom_token_5><custom_token_1>"
        ignored = () if tag or request.emotion == "neutral" else (f"emotion:{request.emotion}",)
        audio = await self._best_take(prompt, len(spoken))
        return SpeechResult(audio, SAMPLE_RATE, voice, ignored)

    async def _best_take(self, prompt: str, characters: int) -> np.ndarray:
        """svara sometimes drags or repeats: retry with another seed if far too long for the text."""
        limit = 3.0 + characters / 8  # seconds; normal speech is about 12 to 15 characters a second
        takes: list[np.ndarray] = []
        for seed in (1, 2, 3):
            options = {"temperature": 0.75, "top_p": 0.9, "repeat_penalty": 1.1, "seed": seed, "num_ctx": 4096,
                       # About 82 tokens make a second of audio; stop runaways early.
                       "num_predict": min(3000, int(limit * 100)), "stop": ["<custom_token_2>"]}
            reply = await self.ollama.generate_raw(self.model, prompt, options)
            try:
                levels = to_levels(reply.text)
            except SpeechError:
                continue
            takes.append(await asyncio.to_thread(self.decoder.decode, levels))
            if not reply.cut_off and takes[-1].size / SAMPLE_RATE <= limit:
                return takes[-1]
            log.warning("Speech take %d ran long (%.1f s), retrying", seed, takes[-1].size / SAMPLE_RATE)
        if not takes:
            raise SpeechError("The speech model returned no audio")
        return min(takes, key=len)
