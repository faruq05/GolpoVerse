"""Small audio operations on mono float32 arrays."""

from __future__ import annotations

import io
import wave

import numpy as np

MIN_SPEED, MAX_SPEED = 0.6, 1.8
MAX_PAUSE_MS = 700


def trim_silence(audio: np.ndarray, rate: int, threshold: float = 0.01, keep_ms: int = 60) -> np.ndarray:
    """Cut dead air at both ends; the narration plan decides the pauses."""
    loud = np.flatnonzero(np.abs(audio) > threshold)
    if loud.size == 0:
        return audio
    margin = rate * keep_ms // 1000
    return audio[max(0, loud[0] - margin):loud[-1] + margin + 1]


def change_speed(audio: np.ndarray, rate: int, speed: float) -> np.ndarray:
    """Faster or slower speech at the same pitch (WSOLA time stretching)."""
    speed = min(MAX_SPEED, max(MIN_SPEED, speed))
    frame = rate * 40 // 1000
    hop = frame // 2
    search = rate * 10 // 1000
    if abs(speed - 1.0) < 0.01 or audio.size < 2 * frame:
        return audio
    window = np.hanning(frame + 1)[:-1].astype(np.float32)  # sums to 1 at half overlap
    length = int(audio.size / speed)
    source = np.pad(audio, (0, 2 * frame + search))
    out = np.zeros(length + frame, dtype=np.float32)
    norm = np.zeros_like(out)
    previous = 0
    for position in range(0, length, hop):
        ideal = int(position * speed)
        if position:
            # Pick the piece near the ideal point that best continues the previous one.
            target = source[previous + hop:previous + hop + frame]
            low = max(0, ideal - search)
            region = source[low:ideal + search + frame]
            if target.size == frame and region.size >= frame:
                ideal = low + int(np.argmax(np.correlate(region, target, mode="valid")))
        piece = source[ideal:ideal + frame]
        if piece.size < frame:
            break
        out[position:position + frame] += piece * window
        norm[position:position + frame] += window
        previous = ideal
    return (out / np.maximum(norm, 1e-3))[:length]


def pause(rate: int, milliseconds: int, speed: float = 1.0) -> np.ndarray:
    """Silence for a planned pause, capped so that narration does not stall."""
    return np.zeros(int(rate * min(milliseconds, MAX_PAUSE_MS) / 1000 / max(speed, 0.1)), dtype=np.float32)


def to_wav(audio: np.ndarray, rate: int) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        handle.writeframes((np.clip(audio, -1.0, 1.0) * 32767).astype("<i2").tobytes())
    return buffer.getvalue()
