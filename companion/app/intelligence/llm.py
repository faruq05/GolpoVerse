"""Ask the local LLM for JSON and validate it, with a strict retry limit."""

from __future__ import annotations

import logging
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from ..ollama_client import OllamaClient

log = logging.getLogger(__name__)
Model = TypeVar("Model", bound=BaseModel)
MAX_ATTEMPTS = 3


class InvalidReply(RuntimeError):
    """The model did not produce valid output within the retry limit."""


def strict_schema(node: object) -> object:
    """Mark every property required: a small model skips optional fields, leaving only defaults."""
    if isinstance(node, dict):
        result = {key: strict_schema(value) for key, value in node.items()}
        if isinstance(result.get("properties"), dict):
            result["required"] = list(result["properties"])
        return result
    if isinstance(node, list):
        return [strict_schema(item) for item in node]
    return node


async def ask_json(client: OllamaClient, model: str, system: str, user: str, output: type[Model]) -> Model:
    prompt = user
    schema = strict_schema(output.model_json_schema())
    for attempt in range(1, MAX_ATTEMPTS + 1):
        reply = await client.chat_json(model, system, prompt, schema)
        try:
            return output.model_validate_json(reply)
        except ValidationError as error:
            # Field locations only: the reply can contain story text, which is never logged.
            problems = "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in error.errors()[:5])
            log.warning("Invalid %s from model, attempt %d: %s", output.__name__, attempt, problems)
            prompt = f"{user}\n\nYour previous answer was invalid ({problems}). Return only valid JSON."
    raise InvalidReply(f"No valid {output.__name__} after {MAX_ATTEMPTS} attempts")
