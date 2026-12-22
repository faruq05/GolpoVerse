"""What every speech engine must provide. Model-specific code stays behind this interface."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Protocol

import numpy as np

from ...schemas.narration import Emotion, Language

Gender = Literal["female", "male"]


class SpeechError(RuntimeError):
    """The engine could not produce audio."""


@dataclass(frozen=True)
class SpeechRequest:
    text: str
    language: Language
    gender: Gender
    emotion: Emotion = "neutral"


@dataclass(frozen=True)
class SpeechResult:
    audio: np.ndarray  # mono float32
    sample_rate: int
    voice: str
    ignored: tuple[str, ...] = ()  # requested controls this engine cannot express


class TTSAdapter(Protocol):
    name: str
    languages: frozenset[str]
    genders: tuple[str, ...]
    emotions: tuple[str, ...]  # emotions it can actually express, besides neutral

    async def problem(self) -> str | None:
        """Why the engine cannot be used right now, or None if it is ready."""

    async def synthesize(self, request: SpeechRequest) -> SpeechResult: ...
