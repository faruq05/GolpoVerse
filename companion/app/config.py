"""Companion configuration, read from STORYVOICE_* environment variables."""

from __future__ import annotations

import os
from functools import lru_cache
import sys
from pathlib import Path
from urllib.parse import urlsplit

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Deliberately a constant: the Companion must never listen beyond loopback.
HOST = "127.0.0.1"
LOOPBACK_NAMES = frozenset({"127.0.0.1", "localhost", "::1"})
# The Chrome extension's fixed id (its manifest carries the matching public key).
EXTENSION_ORIGIN = "chrome-extension://cojdcmggahgcjhfikfpoahdeganmefll"


def default_web_dir() -> Path:
    """The page sits beside the program when installed, and in web-ui/dist when run from the repository."""
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent / "web"
    return Path(__file__).resolve().parents[2] / "web-ui" / "dist"


def default_allowed_origins() -> list[str]:
    """The Vite dev server, when run from the repository only. The installed program allows no extras."""
    if getattr(sys, "frozen", False):
        return []
    return ["http://127.0.0.1:5173", "http://localhost:5173"]


def default_data_dir() -> Path:
    base = os.environ.get("LOCALAPPDATA")
    return Path(base) / "StoryVoice" if base else Path.home() / ".storyvoice"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="STORYVOICE_", extra="ignore")

    port: int = Field(8765, ge=1024, le=65535)
    data_dir: Path = Field(default_factory=default_data_dir)
    ollama_url: str = "http://127.0.0.1:11434"
    llm_model: str = "qwen3.5:4b"
    speech_model: str = "storyvoice-svara"
    model_dir: Path | None = None  # speech model files; defaults to <data_dir>/models
    web_dir: Path = Field(default_factory=lambda: default_web_dir())  # the built page
    # Extra browser origins that may call the API. The Companion's own page is always allowed.
    allowed_origins: list[str] = Field(default_factory=default_allowed_origins)
    log_level: str = "INFO"
    job_cache_minutes: int = Field(60, ge=1, le=600)  # audio kept in memory, across all jobs
    job_ttl_minutes: int = Field(120, ge=5, le=1440)  # finished jobs are forgotten after this

    @property
    def cache_dir(self) -> Path:
        return self.data_dir / "cache"

    @property
    def decoder_path(self) -> Path:
        return (self.model_dir or self.data_dir / "models") / "snac" / "decoder_model.onnx"

    @field_validator("ollama_url")
    @classmethod
    def ollama_must_be_local(cls, value: str) -> str:
        """Story text is sent to Ollama, so it may only live on this machine."""
        parts = urlsplit(value)
        if parts.scheme != "http" or parts.hostname not in LOOPBACK_NAMES:
            raise ValueError("ollama_url must be an http:// loopback address")
        return value.rstrip("/")

    @field_validator("allowed_origins")
    @classmethod
    def no_wildcard_origins(cls, value: list[str]) -> list[str]:
        if any("*" in origin or origin == "null" for origin in value):
            raise ValueError("allowed_origins must list exact origins")
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
