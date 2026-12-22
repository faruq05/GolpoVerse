"""Sends one short Bengali and one English story to the real local model.

Run with: python -m pytest -m ollama -s
"""

import asyncio

import pytest

from app.config import get_settings
from app.ollama_client import OllamaClient

pytestmark = pytest.mark.ollama

STORIES = {
    "bengali": "মায়ের পুরোনো চিঠিটা হাতে নিয়ে রিনা অনেকক্ষণ বসে রইল।",
    "english": '"I\'m perfectly fine," she said, forcing a smile.',
}


@pytest.mark.parametrize("language", STORIES)
def test_model_answers(language):
    settings = get_settings()

    async def ask() -> str:
        client = OllamaClient(settings.ollama_url)
        try:
            return await client.chat(
                settings.llm_model, "In one English sentence, say how this passage feels.", STORIES[language]
            )
        finally:
            await client.aclose()

    reply = asyncio.run(ask())
    print(f"\n{language}: {reply}")
    assert reply.strip()
