"""Offline word-frequency lookups against a list of words, most common first.

A word's position in the list is its rank. Two kinds of file work:

- Hermit Dave's FrequencyWords (https://github.com/hermitdave/FrequencyWords),
  plain text with one "word count" pair per line:

      the 23135851162
      be  12545825841

- a .json file holding an array of words: ["the", "be", ...]
"""

from __future__ import annotations

import json
import os
from typing import NamedTuple, Optional


class _WordList(NamedTuple):
    by_spelling: dict
    ignoring_case: dict


# path -> (mtime, word list)
_cache: dict = {}


def _json_words(f) -> list:
    words = json.load(f)
    if not isinstance(words, list):
        raise ValueError("not an array of words")
    return words


def _text_words(f) -> list:
    rows = (line.split() for line in f)
    return [row[0] for row in rows if len(row) >= 2]


def load_list(path: str) -> _WordList:
    mtime = os.path.getmtime(path)
    cached = _cache.get(path)
    if cached is not None and cached[0] == mtime:
        return cached[1]

    read = _json_words if path.lower().endswith(".json") else _text_words
    with open(path, "r", encoding="utf-8-sig") as f:
        words = read(f)

    word_list = _WordList({}, {})
    for rank, word in enumerate(words, 1):
        if isinstance(word, str):
            word_list.by_spelling.setdefault(word, str(rank))
            word_list.ignoring_case.setdefault(word.lower(), str(rank))

    _cache[path] = (mtime, word_list)
    return word_list


def lookup(word: str, path: str) -> Optional[str]:
    """The word's rank, e.g. "255" for the 255th most common word.

    The same spelling comes first, because capitals can make it another word:
    German "Weg" is a path, "weg" means gone.
    """
    if not word or not path:
        return None
    try:
        words = load_list(path)
    except (OSError, ValueError):  # ValueError: broken JSON or another encoding
        return None
    word = word.strip()
    return words.by_spelling.get(word) or words.ignoring_case.get(word.lower())
