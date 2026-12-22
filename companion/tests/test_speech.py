import asyncio
import io
import json
import wave

import httpx
import numpy as np
import pytest

from app.audio.processor import change_speed, pause, trim_silence
from app.ollama_client import OllamaClient
from app.speech.adapters.base import SpeechError, SpeechRequest
from app.speech.adapters.svara import SAMPLE_RATE, SvaraAdapter, to_levels
from app.speech.voice_router import UnsupportedLanguage, VoiceRouter
from conftest import make_client

FRAME = "".join(f"<custom_token_{10 + i * 4096 + i}>" for i in range(7))


class FakeDecoder:
    """One second of tone per frame."""

    def decode(self, levels):
        seconds = levels[0].shape[1]
        return 0.5 * np.sin(np.arange(seconds * SAMPLE_RATE) * 0.05).astype(np.float32)


def adapter(tmp_path, replies, seen=None):
    def handle(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/tags":
            return httpx.Response(200, json={"models": [{"name": "voice:latest"}]})
        body = json.loads(request.content)
        if seen is not None:
            seen.append(body)
        return httpx.Response(200, json={"response": replies.pop(0), "done_reason": "stop"})

    (tmp_path / "decoder.onnx").write_bytes(b"x")
    client = OllamaClient("http://127.0.0.1:11434", transport=httpx.MockTransport(handle))
    return SvaraAdapter(client, "voice", tmp_path / "decoder.onnx", FakeDecoder(), decoder_sha256=None)


def test_tokens_become_three_code_levels():
    levels = to_levels(FRAME * 2)
    assert [level.tolist() for level in levels] == [[[0, 0]], [[1, 4, 1, 4]], [[2, 3, 5, 6, 2, 3, 5, 6]]]
    with pytest.raises(SpeechError):
        to_levels("no tokens")


def test_voice_and_emotion_tag(tmp_path):
    seen = []
    result = asyncio.run(adapter(tmp_path, [FRAME], seen).synthesize(SpeechRequest("Hello.", "en", "male", "sad")))
    assert "English (Indian) (Male): Hello. <sad><custom_token_4>" in seen[0]["prompt"]
    assert seen[0]["raw"] is True
    assert (result.voice, result.ignored) == ("English (Indian) (Male)", ())


def test_unsupported_emotion_is_reported(tmp_path):
    result = asyncio.run(adapter(tmp_path, [FRAME]).synthesize(SpeechRequest("রিনা।", "mixed", "female", "tense")))
    assert (result.voice, result.ignored) == ("Bengali (Female)", ("emotion:tense",))


def test_runaway_take_is_retried(tmp_path):
    seen = []
    result = asyncio.run(adapter(tmp_path, [FRAME * 20, FRAME], seen).synthesize(SpeechRequest("Hi.", "en", "female")))
    assert result.audio.size == SAMPLE_RATE
    assert [body["options"]["seed"] for body in seen] == [1, 2]


def test_router_refuses_unknown_language(tmp_path):
    router = VoiceRouter([adapter(tmp_path, [])])
    with pytest.raises(UnsupportedLanguage):
        asyncio.run(router.route("und"))
    assert asyncio.run(router.route("bn")).name == "svara-tts-v1"


@pytest.mark.parametrize("speed", [0.7, 1.25, 1.6])
def test_speed_changes_length_not_pitch(speed):
    tone = np.sin(2 * np.pi * 220 * np.arange(SAMPLE_RATE * 2) / SAMPLE_RATE).astype(np.float32)
    out = change_speed(tone, SAMPLE_RATE, speed)
    assert abs(out.size - tone.size / speed) <= 1
    middle = out[2000:-2000]
    crossings = np.count_nonzero(np.diff(np.signbit(middle)))
    assert abs(crossings / 2 / (middle.size / SAMPLE_RATE) - 220) < 6


def test_silence_is_trimmed_and_pauses_capped():
    audio = np.concatenate([np.zeros(SAMPLE_RATE), np.full(SAMPLE_RATE, 0.5), np.zeros(SAMPLE_RATE)])
    assert trim_silence(audio, SAMPLE_RATE).size < SAMPLE_RATE * 1.2
    assert pause(SAMPLE_RATE, 3000).size == int(SAMPLE_RATE * 0.7)


def post(tmp_path, body, replies):
    with make_client(tmp_path, voices=VoiceRouter([adapter(tmp_path, replies)])) as client:
        token = (tmp_path / "auth_token").read_text()
        return client.post("/api/v1/speech", json=body, headers={"Authorization": f"Bearer {token}"})


def test_speech_endpoint_returns_wav(tmp_path):
    response = post(tmp_path, {"text": "The door opened.", "gender": "male", "speed": 1.25}, [FRAME])
    assert response.status_code == 200
    assert response.headers["x-storyvoice-voice"] == "English (Indian) (Male)"
    with wave.open(io.BytesIO(response.content)) as handle:
        assert handle.getframerate() == SAMPLE_RATE
        assert 0.75 < handle.getnframes() / SAMPLE_RATE < 0.85


def test_speech_endpoint_limits(tmp_path):
    assert post(tmp_path, {"text": "मौसम आज अच्छा है।"}, []).status_code == 422
    assert post(tmp_path, {"text": "Hi.", "speed": 3}, []).status_code == 422
    assert post(tmp_path, {"text": "a" * 401}, []).status_code == 422
