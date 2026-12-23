import pytest
from pydantic import ValidationError

from app.config import HOST, Settings
from app.ollama_client import has_model
from app.security import load_or_create_token, write_new_token


def test_binds_loopback_only():
    assert HOST == "127.0.0.1"


@pytest.mark.parametrize("url", ["http://example.com:11434", "http://192.168.0.5:11434",
                                 "https://api.example.com", "http://127.0.0.1.example.com"])
def test_remote_ollama_is_rejected(url):
    with pytest.raises(ValidationError):
        Settings(ollama_url=url)


@pytest.mark.parametrize("origin", ["*", "null"])
def test_wildcard_origin_is_rejected(origin):
    with pytest.raises(ValidationError):
        Settings(allowed_origins=[origin])


def test_token_persists_and_rotates(tmp_path):
    first = load_or_create_token(tmp_path)
    assert len(first) >= 32
    assert load_or_create_token(tmp_path) == first
    assert write_new_token(tmp_path) != first


def test_has_model():
    assert has_model(["qwen3.5:4b"], "qwen3.5:4b")
    assert has_model(["phi:latest"], "phi")
    assert not has_model(["qwen3.5:4b"], "qwen3.5:9b")


def test_installed_program_allows_no_dev_server_origin(monkeypatch):
    monkeypatch.setattr("sys.frozen", True, raising=False)
    assert Settings().allowed_origins == []
