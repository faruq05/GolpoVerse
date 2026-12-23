import time

import pytest
from fastapi.testclient import TestClient

from app.api.pair import PairingDesk
from app.config import EXTENSION_ORIGIN, Settings
from app.main import create_app

HEADERS = {"Origin": EXTENSION_ORIGIN}


@pytest.fixture
def make_client(tmp_path):
    def make(confirm, clock=time.monotonic):
        settings = Settings(data_dir=tmp_path, web_dir=tmp_path / "missing", ollama_url="http://127.0.0.1:9")
        app = create_app(settings)
        app.state.pairing = PairingDesk(confirm, clock)
        return TestClient(app, base_url="http://127.0.0.1:8765")

    return make


def ask(client):
    return client.post("/api/v1/pair/request", headers=HEADERS, content=b"")


def claim(client, pairing):
    body = {"id": pairing["id"], "secret": pairing["secret"]}
    for _ in range(100):
        answer = client.post("/api/v1/pair/claim", headers=HEADERS, json=body)
        if answer.status_code != 202:
            break
        time.sleep(0.02)
    return answer


def test_allow_hands_the_token_over_once(make_client):
    shown = []
    with make_client(lambda code: shown.append(code) or True) as client:
        pairing = ask(client).json()
        answer = claim(client, pairing)
        assert answer.json()["token"] == client.app.state.auth_token
        assert shown == [pairing["code"]]
        assert claim(client, pairing).status_code == 410


def test_refused_means_no_token_and_a_pause(make_client):
    with make_client(lambda code: False) as client:
        answer = claim(client, ask(client).json())
        assert answer.status_code == 403 and "token" not in answer.text
        assert ask(client).status_code == 429


@pytest.mark.parametrize("headers", [
    {}, {"Origin": "http://127.0.0.1:8765"}, {"Origin": "http://example.com"},
    {"Origin": "chrome-extension://abcdefghijklmnopabcdefghijklmnop"},
])
def test_only_the_extension_may_ask_or_claim(make_client, headers):
    with make_client(lambda code: pytest.fail("the user must not be asked")) as client:
        assert client.post("/api/v1/pair/request", headers=headers, content=b"").status_code == 403
        body = {"id": "x", "secret": "y"}
        assert client.post("/api/v1/pair/claim", headers=headers, json=body).status_code == 403


def test_wrong_secret_and_expired_requests_get_nothing(make_client):
    now = [1000.0]
    with make_client(lambda code: True, lambda: now[0]) as client:
        pairing = ask(client).json()
        assert claim(client, {**pairing, "secret": "wrong"}).status_code == 410
        now[0] += 121
        assert claim(client, pairing).status_code == 410
