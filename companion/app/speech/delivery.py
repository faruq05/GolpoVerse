"""Turn the narration plan into the few controls the voice really has.

svara offers four emotion tags and nothing for pitch or speed. Pace is applied to the finished
audio, and punctuation shapes the silence between lines.
"""

from __future__ import annotations

from ..audio.processor import MAX_PAUSE_MS

TAG_MIN_INTENSITY = 0.35  # below this a tag would overplay the line
_PACE = {"slow": 0.92, "normal": 1.0, "fast": 1.08}
_EMOTION_PACE = {"sad": 0.96, "tender": 0.96, "tense": 0.96, "excited": 1.04}


def voiced_emotion(emotion: str, intensity: float) -> str:
    return emotion if intensity >= TAG_MIN_INTENSITY else "neutral"


def speaking_speed(pace: str, emotion: str, intensity: float) -> float:
    feeling = _EMOTION_PACE.get(emotion, 1.0) if intensity >= TAG_MIN_INTENSITY else 1.0
    return round(min(1.1, max(0.9, _PACE.get(pace, 1.0) * feeling)), 3)


def line_pauses(text: str, before_ms: int, after_ms: int, ends_paragraph: bool) -> tuple[int, int]:
    """Make the planned pauses agree with how the line ends."""
    end = text.rstrip().rstrip("\"'\u201d\u2019)]* ")
    if end.endswith(("...", "\u2026")):
        after_ms = max(after_ms, 650)
    elif end.endswith(("\u2014", "-")):
        after_ms = min(after_ms, 150)  # cut off: the next line comes in quickly
    elif end.endswith((".", "!", "?", "\u0964")):
        after_ms = max(after_ms, 250)
    elif end.endswith((",", ";", ":")):
        after_ms = min(after_ms, 200)
    if ends_paragraph:
        after_ms = max(after_ms, 500)
    return min(before_ms, MAX_PAUSE_MS), min(after_ms, MAX_PAUSE_MS)
