"""Story analysis and narration plan models.

The plan is model-agnostic: speech adapters (Phase 3) translate it into what a voice can do.
`source_text` is always cut from the user's input by offset and never comes from the LLM.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

Language = Literal["bn", "en", "mixed", "und"]
# Kept small so every value can be mapped to a voice style. svara-TTS has tags for
# happy, sad, anger and fear; the rest are approximated by the adapter.
Emotion = Literal["neutral", "happy", "excited", "sad", "anger", "fear", "tense", "sarcastic", "tender"]
Pace = Literal["slow", "normal", "fast"]


class Character(BaseModel):
    name: str
    gender: Literal["male", "female", "unknown"] = "unknown"
    description: str = ""


class StoryAnalysis(BaseModel):
    premise: str = ""
    atmosphere: str = ""
    perspective: Literal["first_person", "third_person", "other", "unknown"] = "unknown"
    scene: str = ""
    characters: list[Character] = []
    emotional_arc: str = ""


class SegmentDirection(BaseModel):
    """What the LLM decides about one segment."""

    # Field order is the order the model writes in: who and why come before the emotion label.
    index: int
    speaker: str = "narrator"
    subtext: str = ""
    delivery: str = ""
    emotion: Emotion = "neutral"
    pace: Pace = "normal"
    intensity: float = Field(0.3, ge=0, le=1)
    emphasis: list[str] = []
    pause_before_ms: int = Field(0, ge=0, le=3000)
    pause_after_ms: int = Field(300, ge=0, le=3000)
    confidence: float = Field(0.5, ge=0, le=1)


class NarrationSegment(BaseModel):
    segment_id: str
    source_text: str
    start: int
    end: int
    paragraph: int
    language: Language
    language_confidence: float
    speaker: str
    emotion: Emotion
    subtext: str
    delivery: str
    pace: Pace
    intensity: float
    emphasis: list[str]
    pause_before_ms: int
    pause_after_ms: int
    confidence: float
    supported_controls: list[str] = []


class NarrationPlan(BaseModel):
    language: Language
    analysis: StoryAnalysis
    segments: list[NarrationSegment]
    model: str
    warnings: list[str] = []
