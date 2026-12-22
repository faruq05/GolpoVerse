"""Split a story into narration units by offset, so the original text is never altered."""

from __future__ import annotations

import re
from dataclasses import dataclass

# A sentence ends at terminal punctuation (plus any closing quotes) followed by space or the end.
_SENTENCE_END = re.compile(r"(?:[.!?…]+|[।॥])[\"'”’)\]]*(?=\s|$)")
_QUOTED = re.compile(r'"[^"]*"|“[^”]*”')
_PARAGRAPH = re.compile(r"[^\n]+")
_ABBREVIATION = re.compile(r"\b(?:Mr|Mrs|Ms|Dr|Prof|St|Jr|Sr|vs|etc|ডা|মো)\.$")


@dataclass(frozen=True)
class Segment:
    start: int
    end: int
    paragraph: int
    text: str


def _sentences(paragraph: str) -> list[tuple[int, int]]:
    spans: list[tuple[int, int]] = []
    start = 0
    quotes = [m.span() for m in _QUOTED.finditer(paragraph)]
    for match in _SENTENCE_END.finditer(paragraph):
        end = match.end()
        # One speaker's quoted words stay together (over-long ones are split later).
        if any(left < end < right - 1 for left, right in quotes):
            continue
        if _ABBREVIATION.search(paragraph[:end]):
            continue
        # Keep `"We won!" she said.` together: a lower-case continuation is the same sentence.
        if paragraph[end:].lstrip()[:1].islower():
            continue
        spans.append((start, end))
        start = end
    if paragraph[start:].strip():
        spans.append((start, len(paragraph)))
    return spans


def _split_long(text: str, start: int, end: int, limit: int) -> list[tuple[int, int]]:
    """Break an over-long sentence at a comma-like mark, else at a space."""
    spans = []
    while end - start > limit:
        window = text[start:start + limit]
        cut = max(window.rfind(mark) for mark in (",", ";", ":", "—")) + 1
        if cut < limit // 3:
            cut = window.rfind(" ") + 1 or limit
        spans.append((start, start + cut))
        start += cut
    spans.append((start, end))
    return spans


def _has_quote(text: str) -> bool:
    return any(mark in text for mark in '"“”')


def segment_text(text: str, target_chars: int = 140, max_chars: int = 260) -> list[Segment]:
    """Sentences, with short neighbours of the same paragraph joined. Dialogue is not merged."""
    segments: list[Segment] = []
    for paragraph_index, paragraph in enumerate(_PARAGRAPH.finditer(text)):
        offset = paragraph.start()
        units: list[tuple[int, int]] = []
        for start, end in _sentences(paragraph.group()):
            units.extend(_split_long(text, offset + start, offset + end, max_chars))
        merged: list[tuple[int, int]] = []
        for start, end in units:
            if merged:
                previous_start, previous_end = merged[-1]
                if (end - previous_start <= target_chars
                        and not _has_quote(text[previous_start:previous_end])
                        and not _has_quote(text[start:end])):
                    merged[-1] = (previous_start, end)
                    continue
            merged.append((start, end))
        for start, end in merged:
            raw = text[start:end]
            stripped = raw.strip()
            if stripped:
                begin = start + len(raw) - len(raw.lstrip())
                segments.append(Segment(begin, begin + len(stripped), paragraph_index, stripped))
    return segments


def split_sections(text: str, segments: list[Segment], max_chars: int = 2500) -> list[list[Segment]]:
    """Group segments so that no single LLM request holds an unbounded amount of story."""
    sections: list[list[Segment]] = []
    for segment in segments:
        if sections and segment.end - sections[-1][0].start <= max_chars:
            sections[-1].append(segment)
        else:
            sections.append([segment])
    return sections
