import json
from pathlib import Path

import pytest

from app.intelligence.segmenter import segment_text, split_sections
from app.speech.language_detector import ScriptAndLangidDetector

CORPUS = json.loads(
    (Path(__file__).parents[2] / "model-benchmarks" / "test-corpus" / "corpus.json").read_text(encoding="utf-8")
)["passages"]
detector = ScriptAndLangidDetector()


@pytest.mark.parametrize("passage", CORPUS, ids=lambda p: p["id"])
def test_corpus_language(passage):
    assert detector.detect(passage["text"]).language == passage["language"]


@pytest.mark.parametrize("text", [
    "Bonjour, comment allez-vous aujourd'hui mon ami ?",
    "Das Wetter ist heute wirklich sehr schön und warm.",
    "मौसम आज बहुत अच्छा है।",
    "মই আপোনাক ভাল পাওঁ, ৰাতিপুৱা লগ পাম।",
    "1234 !!!",
])
def test_unsupported_is_not_guessed(text):
    assert detector.detect(text).language == "und"


@pytest.mark.parametrize("passage", CORPUS, ids=lambda p: p["id"])
def test_segments_keep_the_source(passage):
    text = passage["text"]
    segments = segment_text(text)
    assert all(text[s.start:s.end] == s.text for s in segments)
    assert "".join("".join(s.text.split()) for s in segments) == "".join(text.split())


def test_dialogue_tags_stay_with_the_quote():
    segments = segment_text('"We got it!" she said. Dr. Rahman smiled.\n\n"Why?" He left.')
    assert [s.text for s in segments] == ['"We got it!" she said.', "Dr. Rahman smiled.", '"Why?"', "He left."]
    assert [s.paragraph for s in segments] == [0, 0, 1, 1]


def test_quoted_sentences_stay_together():
    segments = segment_text('"So? What did he say?" her brother asked. "Stay there. I am coming."')
    assert [s.text for s in segments] == ['"So? What did he say?" her brother asked.', '"Stay there. I am coming."']


def test_long_text_is_bounded():
    text = "word " * 400 + "। " + "আমি যাই। " * 700
    segments = segment_text(text)
    assert max(len(s.text) for s in segments) <= 260
    sections = split_sections(text, segments)
    assert len(sections) > 1
    assert all(section[-1].end - section[0].start <= 2500 for section in sections)
    assert [s for section in sections for s in section] == segments
