"""The speech-ready form of a line. The text the reader sees is never changed.

The voice should follow the punctuation, not name it. Markup, links and citation marks are left
out, a few written forms are spelled the way they are said, and colons, semicolons and dashes
become short pauses.
"""

from __future__ import annotations

import re

from .numbers import number_words, year_words

_HTML = re.compile(r"</?[A-Za-z][^<>\n]*>|<!--.*?-->", re.DOTALL)
_MARKDOWN_LINK = re.compile(r"!?\[([^\]\n]*)\]\([^)\n]*\)")
_CITATION = re.compile(r"\[\^?\d+(?:\s*[,\u2013-]\s*\d+)*\]")
_URL = re.compile(r"(?:https?://|www\.)[^\s<>()]*[^\s<>().,!?;:'\"]", re.IGNORECASE)
_DECORATION = re.compile(r"[-=*_~#]{2,}|\u2022")

# Only forms with one clear meaning. "St." can be Saint or Street, so it is left alone.
_ABBREVIATIONS = (
    (re.compile(r"\bDr\.(?=\s+[A-Z])"), "Doctor"),
    (re.compile(r"\bProf\.(?=\s+[A-Z])"), "Professor"),
    (re.compile(r"\bMr\.(?=\s)"), "Mister"),
    (re.compile(r"\bMrs\.(?=\s)"), "Missus"),
    (re.compile(r"\be\.g\.,?"), "for example,"),
    (re.compile(r"\bi\.e\.,?"), "that is,"),
    (re.compile(r"\betc\.(?=\s+[a-z]|,)"), "and so on"),
    (re.compile(r"\betc\."), "and so on."),
    (re.compile(r"\bvs\.(?=\s)"), "versus"),
)

_DIGITS = r"\d+(?:,\d+)*"
_MONEY = re.compile(rf"([\u00a3$\u20ac\u09f3])\s?({_DIGITS})(?:\.(\d\d))?(?:\s(thousand|million|billion)\b)?")
_CURRENCY = {"\u00a3": ("pound", "pounds", "penny", "pence"), "$": ("dollar", "dollars", "cent", "cents"),
             "\u20ac": ("euro", "euros", "cent", "cents"), "\u09f3": ("taka", "taka", "poisha", "poisha")}
_PERCENT = re.compile(r"(\d+(?:\.\d+)?)\s?%")
_TIME = re.compile(r"\b([01]?\d|2[0-3]):([0-5]\d)\b(?:\s?([AaPp])(?:\.[Mm]\.(?!\s*$|\s+[A-Z])|\.[Mm](?=\.)|[Mm]\b))?")
_YEAR = re.compile(r"\b((?:[Ii]n|[Ss]ince|[Bb]y|[Uu]ntil|[Yy]ear) )(1[1-9]\d\d|20\d\d)\b(?![,.]\d)")
_RANGE = re.compile(r"(?<=\d)\s?\u2013\s?(?=\d)")

_COLONS = re.compile(r"(?<!\d)[:;]|[:;](?!\d)")
_PAUSES = str.maketrans({"\u2014": ",", "\u2013": ",", "\u2026": ",", "\u0964": ".", "\u0965": ".",
                         "\u2018": "'", "\u2019": "'", "(": ",", ")": ","})
# An apostrophe inside a word ("don't") is spoken; a quotation mark is not.
_SINGLE_QUOTE = re.compile(r"(?<![^\W\d_])'|'(?![^\W\d_])")
_DROP = re.compile(r"[\"\u201c\u201d\u00ab\u00bb`*_#<>\[\]{}|\\/~^=]")
_ELLIPSIS = re.compile(r"\.{2,}")
_DASHES = re.compile(r"\s-\s|--+")
_SPACES = re.compile(r"\s+")
_COMMA_GAP = re.compile(r",(?=[^\W\d_])")  # a pause mark needs a space after it, in any script
_SPACE_BEFORE_MARK = re.compile(r"\s+([,.?!])")
_MARK_RUN = re.compile(r"[,.?!](?:\s*[,.?!])+")


def _money(match: re.Match[str]) -> str:
    symbol, amount, cents, scale = match.groups()
    one, many, small_one, small_many = _CURRENCY[symbol]
    value = int(amount.replace(",", ""))
    if value >= 10**12:
        return match.group()
    words = number_words(value)
    if scale:
        point = f" point {' '.join(number_words(int(d)) for d in cents.rstrip('0'))}" if cents and int(cents) else ""
        return f"{words}{point} {scale} {many}"
    spoken = f"{words} {one if value == 1 else many}"
    if cents and int(cents):
        spoken += f" and {number_words(int(cents))} {small_one if int(cents) == 1 else small_many}"
    return spoken


def _time(match: re.Match[str]) -> str:
    hour, minute, half = int(match.group(1)), int(match.group(2)), match.group(3)
    words = number_words(hour)
    if minute:
        words += f" {'oh ' if minute < 10 else ''}{number_words(minute)}"
    elif not half:
        words += " o'clock" if 1 <= hour <= 12 else " hundred"
    return f"{words} {half.upper()}M" if half else words


def _english(text: str) -> str:
    for pattern, words in _ABBREVIATIONS:
        text = pattern.sub(words, text)
    text = _MONEY.sub(_money, text)
    text = _PERCENT.sub(r"\1 percent", text)
    text = _TIME.sub(_time, text)
    text = _YEAR.sub(lambda m: m.group(1) + year_words(int(m.group(2))), text)
    return _RANGE.sub(" to ", text).replace("&", " and ")


def _bengali(text: str) -> str:
    """Digits are left for the voice; only the signs around them are put into words."""
    text = _MONEY.sub(lambda m: m.group().replace(m.group(1), "").strip()
                      + {"\u09f3": " টাকা", "$": " ডলার", "\u00a3": " পাউন্ড", "\u20ac": " ইউরো"}[m.group(1)], text)
    text = re.sub(r"(\d+(?:\.\d+)?)\s?%", r"\1 শতাংশ", text)
    text = re.sub(r"(\d{1,2}):00\b", r"\1টা", text)
    text = re.sub(r"(\d{1,2}):(\d\d)\b", r"\1টা \2", text)
    return _RANGE.sub(" থেকে ", text).replace("&", " এবং ")


def speakable(text: str, language: str = "en") -> str:
    """What the voice is given to read. Empty when there is nothing to say."""
    bengali = language in ("bn", "mixed")
    cleaned = _MARKDOWN_LINK.sub(r"\1", text)
    cleaned = _HTML.sub(" ", cleaned)
    cleaned = _CITATION.sub("", cleaned)
    cleaned = _URL.sub("লিংক" if language == "bn" else "a link", cleaned)
    cleaned = _DECORATION.sub(" ", cleaned)
    cleaned = _bengali(cleaned) if bengali else _english(cleaned)
    cleaned = _COLONS.sub(",", cleaned)
    cleaned = _ELLIPSIS.sub(",", cleaned)
    cleaned = _DASHES.sub(", ", cleaned)
    cleaned = cleaned.translate(_PAUSES)
    cleaned = _SINGLE_QUOTE.sub("", cleaned)
    cleaned = _DROP.sub(" ", cleaned)
    cleaned = _COMMA_GAP.sub(", ", cleaned)
    cleaned = _SPACE_BEFORE_MARK.sub(r"\1", cleaned)
    # Of several marks in a row, the strongest one decides the pause.
    cleaned = _MARK_RUN.sub(lambda m: next((c for c in m.group() if c in "?!"), "." if "." in m.group() else ","),
                            cleaned)
    cleaned = _SPACES.sub(" ", cleaned).strip().lstrip(",.?! ")
    if cleaned.endswith(","):
        cleaned = cleaned[:-1] + "."
    return cleaned if any(c.isalnum() for c in cleaned) else ""
