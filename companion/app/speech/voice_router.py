"""The registry of speech engines and the choice between them."""

from __future__ import annotations

from collections.abc import Sequence

from ..schemas.narration import Language
from .adapters.base import SpeechError, TTSAdapter


class UnsupportedLanguage(SpeechError):
    """No voice may be assumed for this text."""


class VoiceRouter:
    def __init__(self, adapters: Sequence[TTSAdapter]) -> None:
        """Adapters are listed in order of preference."""
        self.adapters = list(adapters)

    async def route(self, language: Language) -> TTSAdapter:
        candidates = [a for a in self.adapters if language in a.languages]
        if not candidates:
            raise UnsupportedLanguage("Only Bengali and English are supported; choose the language to override")
        problems = []
        for adapter in candidates:
            problem = await adapter.problem()
            if problem is None:
                return adapter
            problems.append(f"{adapter.name}: {problem}")
        raise SpeechError("; ".join(problems))
