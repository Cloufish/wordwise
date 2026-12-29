"""Reads from Wiktionary's own pages what freedictionaryapi.com leaves out.

Chinese is listed under traditional characters, and Japanese mostly under kanji. The pages
of the other spellings only point there: {{zh-see|學習}} on the page of 学习. Kana are
missing from the API as well: {{ja-pron|がっこう}} on the page of 学校.
"""

from __future__ import annotations

import re
import urllib.error
import urllib.parse
import urllib.request
from typing import List, NamedTuple, Optional

from . import net

_URL = "https://en.wiktionary.org/w/index.php?action=raw&title="
_HEADINGS = {"zh": "Chinese", "ja": "Japanese"}
LANGUAGES = tuple(_HEADINGS)

# {{ja-see|食べる|喰べる}}: the first one is the most common spelling.
_TEMPLATE = re.compile(r"\{\{((?:zh|ja)-[a-z-]+)\|([^{}]*)\}\}")
_KANA = re.compile("[ぁ-ゖァ-ヺー]+")
# Some kana stand for many words. Three spellings are enough to find the common ones.
_MAX_SPELLINGS = 3


class Page(NamedTuple):
    # Where the word's entries are, main one first.
    spellings: List[str]
    kana: List[str] = []
    # Why the page couldn't be read.
    error: Optional[str] = None
    # Too many requests: the next word would be refused as well.
    refused: bool = False


def read(word: str, language: str) -> Page:
    request = urllib.request.Request(_URL + urllib.parse.quote(word, safe=""), headers={"User-Agent": net.USER_AGENT})
    try:
        with net.open_url(request) as response:
            page = response.read().decode("utf-8")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return Page([word])
        return Page([word], error=f"Wiktionary HTTP {e.code}: {e.reason}", refused=e.code == 429)
    except urllib.error.URLError as e:
        return Page([word], error=f"network error reaching Wiktionary: {e.reason}")
    except Exception as e:
        return Page([word], error=f"unexpected error reading Wiktionary: {e!r}")

    section = re.search(rf"==\s*{_HEADINGS[language]}\s*==\n(.*?)(?=\n==[^=]|\Z)", page, re.DOTALL)
    spellings, kana = [], []
    for name, content in _TEMPLATE.findall(section.group(1) if section else ""):
        values = [value.strip(" []") for value in content.split("|") if "=" not in value]
        if name.endswith("-see"):
            spellings += values[:1]
            kana += filter(_KANA.fullmatch, values[:1])
        elif name in ("zh-pron", "ja-pron", "ja-noun", "ja-verb", "ja-adj", "ja-pos"):
            spellings.append(word)
            kana += filter(_KANA.fullmatch, values)
    return Page(list(dict.fromkeys(spellings))[:_MAX_SPELLINGS] or [word], list(dict.fromkeys(kana)))
