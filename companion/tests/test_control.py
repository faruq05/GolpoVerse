from conftest import make_client


def test_cancel_with_nothing_running(tmp_path):
    with make_client(tmp_path) as client:
        token = (tmp_path / "auth_token").read_text()
        response = client.post("/api/v1/cancel", json={}, headers={"Authorization": f"Bearer {token}"})
        assert response.status_code == 200 and response.json() == {"cancelled": False}
        assert client.post("/api/v1/cancel", json={}).status_code == 401
