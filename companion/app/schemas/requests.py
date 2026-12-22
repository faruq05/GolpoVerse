from __future__ import annotations

from pydantic import BaseModel, Field, field_validator

MAX_STORY_CHARS = 20_000  # Longer stories need background jobs (Phase 5).


class StoryRequest(BaseModel):
    text: str = Field(min_length=1, max_length=MAX_STORY_CHARS)

    @field_validator("text")
    @classmethod
    def not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("text is blank")
        return value
