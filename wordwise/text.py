"""Reads the text of note fields, which Anki stores as HTML."""

from __future__ import annotations

import re
from typing import List, Set

from anki.utils import strip_html

from . import languages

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
    "el": r"(?:[οη]|το|οι|τα|ένας|μ[ιί]α|ένα)\s+",
    "en": r"(?:the|an?|to)\s+",
    "es": r"(?:el|la|los|las|una?)\s+",
    "fr": r"(?:les?|la|une?|des|se)\s+|[ls]['’]",
    "it": r"(?:il|lo|la|i|gli|le|un[oa]?)\s+|(?:l|un)['’]",
    "nl": r"(?:de|het|een|['’]t|zich)\s+",
    # "a" is a preposition as well: "a partir de".
    "pt": r"(?:os?|as|uma?|uns|umas)\s+|a\s+(?=\S+$)",
}
# What can follow a word: Polish "uczyć się".
_ENDINGS = {"pl": r"\s+się"}

# Notes in brackets, such as readings: "学校(がっこう)" and Anki's furigana "学校[がっこう]".
_BRACKETS = re.compile(r"\([^()]*\)|\[[^\[\]]*\]|（[^（）]*）|【[^【】]*】|［[^［］]*］")
# "beau, belle", "hond; honden", "学习／學習"
_SEPARATOR = re.compile("[,;/、，；／،؛]")
# "bello -a", "καλός -ή -ό"
_FURTHER_ENDINGS = re.compile(r"\s+[-–~]\S.*$")
# Vowel marks, and the line that only stretches a word. Neither is part of the spelling.
_ARABIC_MARKS = re.compile("[\u064b-\u065f\u0670\u0640]")

# What can be left out if the dictionary doesn't list a word: the article that is part of
# Arabic words, Vietnamese classifiers, and what makes other words of Japanese nouns.
_SHORTER = {
    "ar": r"ال(?=..)",
    "ja": "(?:する|な)$",
    "pt": "-se$",
    "vi": r"(?:con|cái|chiếc|quyển|cuốn|quả|trái|cây|bức|tờ|người|ngôi|tòa|bông|đôi|sự|việc)\s+",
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
    language = languages.base(language)
    bare = _BRACKETS.sub("" if language in ("ja", "zh") else " ", word)
    first = _FURTHER_ENDINGS.sub("", _SEPARATOR.split(bare)[0].strip())
    if language in ("ja", "zh"):
        # Neither is written with spaces, but furigana need one: "お 茶[ちゃ]".
        first = "".join(first.split())
    if language == "ar":
        first = _ARABIC_MARKS.sub("", first)
    if language in _ARTICLES:
        first = re.sub(rf"^(?:{_ARTICLES[language]})(?=\S)", "", first, flags=re.IGNORECASE)
    if language in _ENDINGS:
        first = re.sub(rf"(?<=\S)(?:{_ENDINGS[language]})$", "", first)
    return first or word


def shorter(word: str, language: str) -> str:
    """Another spelling to look up: "con mèo" -> "mèo". Empty if there is none."""
    language = languages.base(language)
    if language not in _SHORTER:
        return ""
    pattern = _SHORTER[language]
    found = re.sub(pattern if pattern.endswith("$") else f"^{pattern}", "", word, flags=re.IGNORECASE)
    return "" if found == word else found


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
        meaning = _LABELS.sub("", _ITEM_MARKER.sub("", line))
        meaning = re.split("[;；]", meaning)[0].strip()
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
