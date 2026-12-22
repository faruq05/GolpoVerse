import json

import httpx

from conftest import make_client

STORY = '"I\'m perfectly fine," she said, forcing a smile.\n\nরিনা চুপ করে রইল।'


def llm(analysis_reply=None, plan_reply=None):
    """A stand-in for Ollama that records what it was asked."""
    calls = []

    def handle(request: httpx.Request) -> httpx.Response:
        if request.url.path != "/api/chat":
            return httpx.Response(200, json={"version": "x", "models": []})
        body = json.loads(request.content)
        calls.append(body)
        if "directions" in body["format"]["properties"]:
            content = plan_reply if plan_reply is not None else json.dumps({"directions": [
                {"index": 0, "emotion": "sad", "speaker": "she", "emphasis": ["perfectly fine", "not there"]},
                {"index": 1, "emotion": "neutral"},
            ]})
        else:
            content = analysis_reply or json.dumps(
                {"premise": "A woman hides sadness.", "characters": [{"name": "রিনা", "gender": "female"}]})
        return httpx.Response(200, json={"message": {"content": content}})

    return handle, calls


def post(tmp_path, handler, path="/api/v1/plan", text=STORY):
    with make_client(tmp_path, handler) as client:
        token = (tmp_path / "auth_token").read_text()
        return client.post(path, json={"text": text}, headers={"Authorization": f"Bearer {token}"})


def test_plan_keeps_source_and_validates_emphasis(tmp_path):
    handler, _ = llm()
    body = post(tmp_path, handler).json()
    first, second = body["segments"]
    assert STORY[first["start"]:first["end"]] == first["source_text"]
    assert first["emotion"] == "sad"
    assert first["emphasis"] == ["perfectly fine"]
    assert (first["language"], second["language"], body["language"]) == ("en", "bn", "mixed")
    assert body["analysis"]["characters"][0]["name"] == "রিনা"
    assert body["warnings"] == []


def test_bad_model_output_is_retried_then_neutral(tmp_path):
    handler, calls = llm(plan_reply="not json")
    body = post(tmp_path, handler).json()
    assert [s["emotion"] for s in body["segments"]] == ["neutral", "neutral"]
    assert [s["confidence"] for s in body["segments"]] == [0, 0]
    assert body["warnings"]
    assert len([c for c in calls if "directions" in c["format"]["properties"]]) == 3


def test_model_is_asked_for_every_field(tmp_path):
    handler, calls = llm()
    post(tmp_path, handler)
    direction = calls[-1]["format"]["$defs"]["SegmentDirection"]
    assert direction["required"] == list(direction["properties"])
    assert list(direction["properties"]).index("subtext") < list(direction["properties"]).index("emotion")


def test_analysis_failure_is_reported(tmp_path):
    handler, _ = llm(analysis_reply="{broken")
    assert post(tmp_path, handler, "/api/v1/analysis").status_code == 502


def test_ollama_down_is_503(tmp_path):
    def refuse(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused", request=request)

    assert post(tmp_path, refuse).status_code == 503


def test_input_limits(tmp_path):
    handler, _ = llm()
    assert post(tmp_path, handler, text="   ").status_code == 422
    assert post(tmp_path, handler, text="a" * 20_001).status_code == 422
    assert post(tmp_path, handler, text="a" * 130_000).status_code == 413


def test_plan_needs_token(client):
    assert client.post("/api/v1/plan", json={"text": "Hi."}).status_code == 401
