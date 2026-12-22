from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator

from ..audio.processor import MAX_SPEED, MIN_SPEED
from .narration import Emotion

MAX_LINE_CHARS = 400
MAX_STORY_CHARS = 20_000  # Longer stories need background jobs (Phase 5).


class StoryRequest(BaseModel):
    text: str = Field(min_length=1, max_length=MAX_STORY_CHARS)

    @field_validator("text")
    @classmethod
    def not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("text is blank")
        return value


class SpeechBody(BaseModel):
    text: str = Field(min_length=1, max_length=MAX_LINE_CHARS)
    language: Literal["auto", "bn", "en"] = "auto"
    gender: Literal["female", "male"] = "female"
    emotion: Emotion = "neutral"
    speed: float = Field(1.0, ge=MIN_SPEED, le=MAX_SPEED)

    @field_validator("text")
    @classmethod
    def not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("text is blank")
        return value
