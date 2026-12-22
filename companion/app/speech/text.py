"""Make story text easy for the voice to read aloud.

The voice should follow the punctuation, not name it. Colons, semicolons and dashes become short
pauses, sentence ends stay as they are, and symbols that have no spoken form are dropped.
"""

from __future__ import annotations

import re

_PAUSES = str.maketrans({":": ",", ";": ",", "\u2014": ",", "\u2013": ",", "\u2026": ",", "\u0964": "."})
_DROP = re.compile(r"[\"\u201c\u201d\u2018\u2019`*_#<>\[\]{}()|\\/~^]")
_ELLIPSIS = re.compile(r"\.{2,}")
_SPACES = re.compile(r"\s+")
_COMMA_GAP = re.compile(r",(?=[^\W\d_])")  # a pause mark needs a space after it, in any script
_SPACE_BEFORE_MARK = re.compile(r"\s+([,.?!])")
_REPEATED_MARK = re.compile(r"([,.?!])(?:\s*[,.?!])+")


def speakable(text: str) -> str:
    cleaned = text.translate(_PAUSES)
    cleaned = _DROP.sub(" ", cleaned)
    cleaned = _ELLIPSIS.sub(",", cleaned)
    cleaned = _COMMA_GAP.sub(", ", cleaned)
    cleaned = _SPACE_BEFORE_MARK.sub(r"\1", cleaned)
    cleaned = _REPEATED_MARK.sub(lambda m: m.group(1) if m.group(1) != "," else ",", cleaned)
    return _SPACES.sub(" ", cleaned).strip()
