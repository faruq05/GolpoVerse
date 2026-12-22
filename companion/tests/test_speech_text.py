from app.speech.delivery import line_pauses, speaking_speed, voiced_emotion
from app.speech.numbers import number_words, year_words
from app.speech.text import speakable


def test_colons_and_semicolons_become_short_pauses():
    assert speakable("She paused: then she spoke; softly") == "She paused, then she spoke, softly"


def test_sentence_marks_stay_for_prosody():
    assert speakable("Really? Yes! Go on.") == "Really? Yes! Go on."


def test_ellipsis_and_dashes_become_pauses():
    assert speakable("Wait... I thought\u2014no") == "Wait, I thought, no"


def test_quotes_are_dropped_but_apostrophes_stay():
    assert speakable("He said \u201cI don\u2019t know\u201d (quietly) *again*") == "He said I don't know, quietly, again"
    assert speakable("'Fine,' she said.") == "Fine, she said."


def test_markup_links_and_citations_are_not_spoken():
    assert speakable("## The **End**") == "The End"
    assert speakable("<em>Run</em> now[12].") == "Run now."
    assert speakable("Read [the letter](https://example.com/a) today.") == "Read the letter today."
    assert speakable("See https://example.com/x?y=1.") == "See a link."
    assert speakable("* * *") == ""
    assert speakable("---") == ""


def test_written_forms_are_said_naturally():
    assert speakable("Dr. Rahman paid \u00a325 at 3:30 PM.") == (
        "Doctor Rahman paid twenty-five pounds at three thirty PM.")
    assert speakable("It cost $1,200.50 in 2026.") == (
        "It cost one thousand two hundred dollars and fifty cents in twenty twenty-six.")
    assert speakable("Call at 9:05, or 5:00.") == "Call at nine oh five, or five o'clock."


def test_bengali_rules():
    assert speakable("সে বলল, হ্যাঁ\u0964", "bn") == "সে বলল, হ্যাঁ."
    assert speakable("দাম \u09f3২৫", "bn") == "দাম ২৫ টাকা"
    assert speakable("৩:৩০ এ এসো", "bn") == "৩টা ৩০ এ এসো"


def test_number_words():
    assert number_words(1_000_005) == "one million five"
    assert year_words(1905) == "nineteen oh five"
    assert year_words(2004) == "two thousand four"


def test_delivery_is_gentle_and_only_for_clear_feelings():
    assert voiced_emotion("sad", 0.2) == "neutral"
    assert voiced_emotion("sad", 0.6) == "sad"
    assert speaking_speed("normal", "neutral", 0.3) == 1.0
    assert speaking_speed("slow", "sad", 0.8) == 0.9
    assert speaking_speed("fast", "excited", 0.8) == 1.1


def test_pauses_follow_how_the_line_ends():
    assert line_pauses("I thought you would stay...", 0, 300, False) == (0, 650)
    assert line_pauses("But I\u2014", 0, 300, False) == (0, 150)
    assert line_pauses("She left.", 2000, 0, True) == (700, 500)
