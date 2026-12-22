from __future__ import annotations

from typing import Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    service: Literal["storyvoice-companion"] = "storyvoice-companion"
    version: str


class OllamaStatus(BaseModel):
    reachable: bool
    version: str | None = None
    models: list[str] = []
    configured_model: str
    configured_model_available: bool = False


class SpeechEngine(BaseModel):
    name: str
    ready: bool
    problem: str | None = None
    languages: list[str]
    genders: list[str]
    emotions: list[str]


class CapabilitiesResponse(BaseModel):
    ollama: OllamaStatus
    target_languages: list[str]
    story_analysis: bool
    speech_engines: list[SpeechEngine]
    speed_range: tuple[float, float]
