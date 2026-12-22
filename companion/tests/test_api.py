import httpx
import pytest

from conftest import make_client


def test_health_is_open(client):
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "storyvoice-companion", "version": "0.1.0"}


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer wrong"}, {"Authorization": "Basic abc"}])
def test_capabilities_needs_token(client, headers):
    assert client.get("/api/v1/capabilities", headers=headers).status_code == 401


def test_capabilities_reports_ollama(client, auth):
    body = client.get("/api/v1/capabilities", headers=auth).json()
    assert body["ollama"]["reachable"] is True
    assert body["ollama"]["configured_model_available"] is True
    assert body["story_analysis"] is True
    assert [e["ready"] for e in body["speech_engines"]] == [False]
    assert body["speed_range"] == [0.6, 1.8]


def test_capabilities_when_ollama_is_down(tmp_path):
    def refuse(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=request)

    with make_client(tmp_path, refuse) as client:
        token = (tmp_path / "auth_token").read_text()
        response = client.get("/api/v1/capabilities", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json()["ollama"]["reachable"] is False


def test_foreign_origin_is_refused(client, auth):
    response = client.get("/api/v1/capabilities", headers={**auth, "Origin": "https://evil.example"})
    assert response.status_code == 403
    assert "access-control-allow-origin" not in response.headers


def test_allowed_origin_gets_cors_headers(client):
    response = client.options(
        "/api/v1/capabilities",
        headers={"Origin": "http://127.0.0.1:5173", "Access-Control-Request-Method": "GET",
                 "Access-Control-Request-Headers": "Authorization"},
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://127.0.0.1:5173"


def test_foreign_host_is_refused(client):
    assert client.get("/api/v1/health", headers={"Host": "evil.example"}).status_code == 400


def test_docs_are_disabled(client):
    assert client.get("/docs").status_code == 404
    assert client.get("/openapi.json").status_code == 404
