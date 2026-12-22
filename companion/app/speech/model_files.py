"""Checksums for the speech model files the Companion downloads with scripts\\setup-speech.ps1.

A file that does not match is reported as damaged, so the user repairs it rather than getting
silent or broken audio. Checksums are of the files as published on Hugging Face.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

DECODER_SHA256 = "9e2991fce96c3b49c508304e656052f4f6b860fe8432164fcd976eee195fd4f0"  # snac/decoder_model.onnx
VOICE_SHA256 = "1326a7ea31dc44ac85bcd3726405d715b72619496e23d5d031a1de6ff2a6a496"  # svara/svara-v1.Q4_K_M.gguf

_digests: dict[tuple[str, int, int], str] = {}


def sha256_of(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def matches(path: Path, expected: str) -> bool:
    """True when the file has the expected checksum. The digest is kept until the file changes."""
    stat = path.stat()
    key = (str(path), stat.st_size, stat.st_mtime_ns)
    if key not in _digests:
        _digests[key] = sha256_of(path)
    return _digests[key] == expected
