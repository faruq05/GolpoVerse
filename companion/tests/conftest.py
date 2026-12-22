from collections.abc import Iterator

import httpx
import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.ollama_client import OllamaClient


def fake_ollama(request: httpx.Request) -> httpx.Response:
    if request.url.path == "/api/version":
        return httpx.Response(200, json={"version": "0.0-test"})
    if request.url.path == "/api/tags":
        return httpx.Response(200, json={"models": [{"name": "qwen3.5:4b"}]})
    return httpx.Response(404)


def make_client(tmp_path, handler=fake_ollama, voices=None) -> TestClient:
    settings = Settings(data_dir=tmp_path)
    ollama = OllamaClient(settings.ollama_url, transport=httpx.MockTransport(handler))
    return TestClient(create_app(settings, ollama, voices), base_url="http://127.0.0.1:8765")


@pytest.fixture
def client(tmp_path) -> Iterator[TestClient]:
    with make_client(tmp_path) as test_client:
        yield test_client


@pytest.fixture
def auth(client, tmp_path) -> dict[str, str]:
    return {"Authorization": f"Bearer {(tmp_path / 'auth_token').read_text()}"}
