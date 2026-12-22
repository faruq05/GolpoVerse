"""Audio the Companion saves to disk while it runs.

The folder is emptied when the Companion stops, and again at startup in case it was killed before
it could tidy up. Nothing here is a download: the player saves a file only when the user asks.
"""

from __future__ import annotations

import logging
import shutil
import wave
from pathlib import Path

import numpy as np

log = logging.getLogger(__name__)


def clear_cache(path: Path) -> None:
    shutil.rmtree(path, ignore_errors=True)


def reset_cache(path: Path) -> None:
    clear_cache(path)
    path.mkdir(parents=True, exist_ok=True)


def save_line(path: Path, job_id: str, index: int, pcm: np.ndarray, rate: int) -> None:
    folder = path / job_id
    folder.mkdir(parents=True, exist_ok=True)
    with wave.open(str(folder / f"{index:04d}.wav"), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        handle.writeframes(pcm.astype("<i2").tobytes())


def forget_job(path: Path, job_id: str) -> None:
    shutil.rmtree(path / job_id, ignore_errors=True)
