from app.speech.text import speakable


def test_colons_and_semicolons_become_short_pauses():
    assert speakable("She paused: then she spoke; softly") == "She paused, then she spoke, softly"


def test_sentence_marks_stay_for_prosody():
    assert speakable("Really? Yes! Go on.") == "Really? Yes! Go on."


def test_ellipsis_and_dashes_become_pauses():
    assert speakable("Wait... I thought—no") == "Wait, I thought, no"


def test_symbols_without_a_spoken_form_are_dropped():
    assert speakable('He said "hello" (quietly) *again*') == "He said hello quietly again"


def test_bangla_danda_becomes_a_full_stop():
    assert speakable("সে বলল, হ্যাঁ\u0964") == "সে বলল, হ্যাঁ."
