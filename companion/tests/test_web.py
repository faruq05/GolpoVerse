from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


def client_for(tmp_path, web_dir):
    settings = Settings(data_dir=tmp_path, web_dir=web_dir, ollama_url="http://127.0.0.1:9")
    return TestClient(create_app(settings), base_url="http://127.0.0.1:8765")


def test_serves_the_page_with_security_headers(tmp_path):
    site = tmp_path / "site"
    site.mkdir()
    (site / "index.html").write_text("<h1>StoryVoice</h1>", encoding="utf-8")
    with client_for(tmp_path / "data", site) as client:
        page = client.get("/")
        assert page.status_code == 200 and "StoryVoice" in page.text
        assert "default-src 'self'" in page.headers["content-security-policy"]
        assert client.get("/api/v1/health").status_code == 200
        assert client.get("/%2e%2e/data/auth_token").status_code == 404


def test_own_page_origin_is_allowed_and_others_are_not(tmp_path):
    with client_for(tmp_path, tmp_path / "missing") as client:
        assert client.get("/api/v1/health", headers={"Origin": "http://127.0.0.1:8765"}).status_code == 200
        assert client.get("/api/v1/health", headers={"Origin": "http://example.com"}).status_code == 403
        assert client.get("/").status_code == 404


def test_chrome_extension_may_call_the_api(tmp_path):
    from app.config import EXTENSION_ORIGIN

    with client_for(tmp_path, tmp_path / "missing") as client:
        assert client.get("/api/v1/health", headers={"Origin": EXTENSION_ORIGIN}).status_code == 200
        other = "chrome-extension://abcdefghijklmnopabcdefghijklmnop"
        assert client.get("/api/v1/health", headers={"Origin": other}).status_code == 403
