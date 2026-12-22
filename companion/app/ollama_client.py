"""Minimal async client for the local Ollama server."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import httpx


class OllamaError(RuntimeError):
    """Ollama is unreachable or returned something unusable."""


@dataclass(frozen=True)
class RawReply:
    text: str
    cut_off: bool  # stopped by the token limit, not by the model


class OllamaClient:
    def __init__(self, base_url: str, transport: httpx.AsyncBaseTransport | None = None) -> None:
        # trust_env=False: never route story text through an HTTP proxy from the environment.
        self._http = httpx.AsyncClient(base_url=base_url, transport=transport, trust_env=False, timeout=10.0)

    async def aclose(self) -> None:
        await self._http.aclose()

    async def _request(self, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
        try:
            response = await self._http.request(method, path, **kwargs)
            response.raise_for_status()
            body = response.json()
        except (httpx.HTTPError, ValueError) as error:
            raise OllamaError(f"Ollama request {path} failed: {type(error).__name__}") from error
        if not isinstance(body, dict):
            raise OllamaError(f"Ollama request {path} returned unexpected data")
        return body

    async def version(self) -> str:
        return str((await self._request("GET", "/api/version")).get("version", "unknown"))

    async def list_models(self) -> list[str]:
        models = (await self._request("GET", "/api/tags")).get("models", [])
        return sorted(str(model["name"]) for model in models)

    async def chat(self, model: str, system: str, user: str, timeout: float = 600.0) -> str:
        """One non-streaming reply. Phase 2 adds structured output on top of this."""
        body = await self._request(
            "POST",
            "/api/chat",
            json={
                "model": model,
                "stream": False,
                "think": False,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
                "options": {"temperature": 0, "num_ctx": 4096, "num_predict": 200},
            },
            timeout=timeout,
        )
        try:
            return str(body["message"]["content"])
        except (KeyError, TypeError) as error:
            raise OllamaError("Ollama chat reply had no content") from error

    async def chat_json(self, model: str, system: str, user: str, schema: dict[str, Any],
                        timeout: float = 600.0) -> str:
        """One reply constrained to a JSON schema. The caller validates it."""
        body = await self._request(
            "POST",
            "/api/chat",
            json={
                "model": model,
                "stream": False,
                "think": False,
                "format": schema,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
                "options": {"temperature": 0, "seed": 1, "num_ctx": 8192, "num_predict": 3000},
            },
            timeout=timeout,
        )
        try:
            return str(body["message"]["content"])
        except (KeyError, TypeError) as error:
            raise OllamaError("Ollama chat reply had no content") from error

    async def generate_raw(self, model: str, prompt: str, options: dict[str, Any],
                           timeout: float = 600.0) -> RawReply:
        """Complete a prompt exactly as written, without a chat template (used by speech models)."""
        body = await self._request(
            "POST",
            "/api/generate",
            json={"model": model, "prompt": prompt, "raw": True, "stream": False, "options": options},
            timeout=timeout,
        )
        return RawReply(str(body.get("response", "")), body.get("done_reason") == "length")


def has_model(installed: list[str], wanted: str) -> bool:
    """Ollama lists untagged models as name:latest."""
    return wanted in installed or (":" not in wanted and f"{wanted}:latest" in installed)
