"""Reads the text of note fields, which Anki stores as HTML."""

from __future__ import annotations

import re
from typing import List, Set

from anki.utils import strip_html

# What Anki's editor can leave behind in a field that looks empty.
_INVISIBLE = re.compile(r"</?(?:br|div|p|span)\b[^>]*>|&nbsp;|\s", re.IGNORECASE)

_LINE_BREAK = re.compile(
    r"</?(?:br|div|p|[uod]l|li|dt|dd|table|tr|td|th|h[1-6]|hr|blockquote)\b[^>]*>", re.IGNORECASE
)
_SOUND = re.compile(r"\[sound:[^\]]*\]")

# Parts of a dictionary entry: "1." or "[1]" (but not "1.5"), a bullet, "(countable)".
_FIRST_ITEM = re.compile(r"[(\[]?1[.)\]](?!\d)")
_ITEM_MARKER = re.compile(r"^(?:[(\[]?\d{1,2}[.)\]](?!\d)|[•·*–-])\s*")
_LABELS = re.compile(r"^(?:(?:\([^()]*\)|\[[^\[\]]*\])\s*)+")

_ABBREVIATIONS = {
    "n": "noun", "v": "verb", "adj": "adjective", "adv": "adverb", "prep": "preposition", "conj": "conjunction",
}  # fmt: skip
_WORD_TYPES = {
    "noun", "pronoun", "verb", "adjective", "adverb", "preposition", "conjunction", "interjection",
    "determiner", "article", "numeral", "particle", "phrase",
}  # fmt: skip
_TYPE_BY_NAME = {**{name: name for name in _WORD_TYPES}, **_ABBREVIATIONS, "proper noun": "noun"}
# "n. lighthouse"
_LEADING_ABBREVIATION = re.compile(rf"^({'|'.join(_ABBREVIATIONS)})\.\s", re.IGNORECASE)

# What can come before a word on a card, but isn't part of its dictionary entry.
_ARTICLES = {
    "de": r"(?:der|die|das|ein|eine|sich)\s+",
    "en": r"(?:the|an?|to)\s+",
    "es": r"(?:el|la|los|las|una?)\s+",
    "fr": r"(?:les?|la|une?|des|se)\s+|[ls]['’]",
}


def is_blank(value: str) -> bool:
    return not _INVISIBLE.sub("", value)


def _lines(value: str) -> List[str]:
    """The visible lines of a field, without formatting."""
    text = strip_html(_LINE_BREAK.sub("\n", value))
    return [" ".join(line.split()) for line in text.splitlines() if line.strip()]


def plain_text(value: str) -> str:
    """Field content without formatting: "<b>Haus</b>&nbsp;" -> "Haus"."""
    return " ".join(_lines(value))


def sentence(value: str) -> str:
    return plain_text(_SOUND.sub("", value))


def headword(word: str, language: str) -> str:
    """The word as dictionaries list it: "der Hund" -> "Hund", "beau, belle" -> "beau"."""
    first = re.split(r"[,;/]", re.sub(r"\([^)]*\)", " ", word))[0].strip()
    article = _ARTICLES.get(language)
    if article:
        first = re.sub(rf"^(?:{article})(?=\S)", "", first, flags=re.IGNORECASE)
    return first or word


def _is_heading(lines: List[str], i: int) -> bool:
    """Whether a line is only a word type, with something below it."""
    return lines[i].lower().rstrip(".:") in _TYPE_BY_NAME and i + 1 < len(lines)


def first_meaning(definition: str) -> str:
    """The first meaning in a dictionary entry: "Noun<br>1. (countable) house; home" -> "house"."""
    lines = _lines(definition)
    # Headings, grammar and pronunciation can come before a numbered list of meanings.
    start = next((i for i, line in enumerate(lines) if _FIRST_ITEM.match(line)), 0)
    lines = lines[start:]
    for i, line in enumerate(lines):
        meaning = _LABELS.sub("", _ITEM_MARKER.sub("", line)).split(";")[0].strip()
        if meaning and not _is_heading(lines, i):
            return meaning
    return ""


def word_types(definition: str) -> Set[str]:
    """The word types a definition names: "(v.) to take" -> {"verb"}.

    Empty if it names none, as many dictionaries do.
    """
    found = set()
    lines = _lines(definition)
    for i, line in enumerate(lines):
        if _is_heading(lines, i):
            found.add(_TYPE_BY_NAME[line.lower().rstrip(".:")])
            continue
        line = _ITEM_MARKER.sub("", line)
        abbreviation = _LEADING_ABBREVIATION.match(line)
        if abbreviation:
            found.add(_ABBREVIATIONS[abbreviation.group(1).lower()])
        labels = _LABELS.match(line)
        for label in re.findall(r"[^()\[\]]+", labels.group().lower()) if labels else ():
            # "(noun, feminine)" or "(n. f.)", but not "(particle physics)".
            name = label.split(",")[0].strip(" .")
            first = re.split(r"[.\s]", name)[0]
            if name in _TYPE_BY_NAME:
                found.add(_TYPE_BY_NAME[name])
            elif first in _ABBREVIATIONS:
                found.add(_ABBREVIATIONS[first])
    return found
