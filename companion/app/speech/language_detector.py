"""Offline Bengali/English detection. Anything else is reported as `und`, never guessed."""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache
from typing import Protocol

from ..schemas.narration import Language

_WORD = re.compile(r"[\u0980-\u09FF]+|[^\W\d_]+(?:['’][^\W\d_]+)*")
_BENGALI = re.compile(r"[\u0980-\u09FF]")
_ASSAMESE_ONLY = re.compile(r"[\u09F0\u09F1]")  # Assamese forms of ra and wa
_LATIN_WORD = re.compile(r"[A-Za-z]+(?:['’][A-Za-z]+)*")
_ACCENTED = re.compile(r"[À-ÖØ-öø-ÿ]")
# Very common English words: short lines are too little for statistical identification.
_ENGLISH_COMMON = frozenset(
    "the a an and or but if so to of in on at is am are was were be been it its this that these those i you he "
    "she we they me him her us them my your his our their not no yes do does did have has had will would can "
    "could what when where why how who with for from as all just i'm it's don't".split()
)


@dataclass(frozen=True)
class Detection:
    language: Language
    confidence: float


class LanguageDetector(Protocol):
    def detect(self, text: str) -> Detection: ...


@lru_cache
def _identifier():
    from py3langid.langid import MODEL_FILE, LanguageIdentifier

    return LanguageIdentifier.from_model_file(MODEL_FILE, norm_probs=True)


class ScriptAndLangidDetector:
    def detect(self, text: str) -> Detection:
        words = _WORD.findall(text)
        if not words:
            return Detection("und", 0.0)
        bengali = [w for w in words if _BENGALI.search(w)]
        latin = [w for w in words if _LATIN_WORD.fullmatch(w)]
        other = len(words) - len(bengali) - len(latin)
        if other > len(words) / 2 or _ASSAMESE_ONLY.search(text):
            return Detection("und", 0.3)
        if bengali and latin:
            # Any Latin word inside Bengali text is code-switching the voice has to handle.
            return Detection("mixed", round(min(0.99, 0.6 + min(len(bengali), len(latin)) / len(words)), 2))
        if bengali:
            return Detection("bn", round(len(bengali) / len(words), 2))
        return self._latin(text, latin)

    def _latin(self, text: str, latin: list[str]) -> Detection:
        common = sum(w.lower().replace("’", "'") in _ENGLISH_COMMON for w in latin) / len(latin)
        if _ACCENTED.search(text) and common < 0.3:
            return Detection("und", 0.5)
        if common >= 0.25:
            return Detection("en", round(min(0.99, 0.6 + common), 2))
        language, probability = _identifier().classify(text)
        if language == "en":
            return Detection("en", round(float(probability), 2))
        # Too short for the classifier to be trusted against English.
        if len(latin) < 4:
            return Detection("en", 0.4)
        return Detection("und", round(float(probability), 2))


def document_language(detections: list[Detection]) -> Language:
    found = {d.language for d in detections if d.language != "und"}
    if not found:
        return "und"
    return found.pop() if len(found) == 1 else "mixed"
