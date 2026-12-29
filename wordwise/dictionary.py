"""Word lookups on freedictionaryapi.com: gender, IPA and inflected forms in one request.

The API needs no key and returns English Wiktionary's data in the same shape for
every language it covers:

    { "entries": [ { "partOfSpeech": "noun",
                     "pronunciations": [ {"type": "ipa", "text": "/haʊ̯s/"} ],
                     "forms": [ {"word": "Häuser", "tags": ["plural"]} ],
                     "senses": [ {"definition": "house", "tags": ["neuter"]} ] } ] }

Languages are free-text ISO 639-1/639-3 codes, e.g. "de". A word can have several
entries, such as German "See" (der See: lake, die See: sea) or French "être" (to be,
and a being). What the card's definition says helps to pick the right one.
"""

from __future__ import annotations

import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Collection, List, NamedTuple, Optional, Set, Tuple

from . import net

API_BASE = "https://freedictionaryapi.com/api/v1/entries"
DEFAULT_LANGUAGE = "de"

# The site allows 1,000 requests an hour, and refuses many at once as well. The latter
# passes after a moment. Seconds to wait before trying again:
_WAITS = (3, 6)

_GENDER_TAGS = ("masculine", "feminine", "neuter")
# Senses that say little about the word itself: "clipping of Handspiel".
_SIDE_SENSES = {"alt of", "form of", "archaic", "obsolete"}
_COMMON_WORDS = {"a", "an", "the", "of", "to", "be", "or", "and", "in", "on", "at", "for", "with", "by", "as", "is"}


class Reply(NamedTuple):
    word: str
    language: str
    entries: List[dict] = []
    # Why there are no entries.
    error: Optional[str] = None
    # True only if the dictionary responded, which tells "it doesn't have this word"
    # from "the request failed".
    answered: bool = False
    # Too many requests: the next word would be refused as well.
    refused: bool = False


def look_up(word: str, language: str) -> Reply:
    url = f"{API_BASE}/{urllib.parse.quote(language)}/{urllib.parse.quote(word, safe='')}"
    request = urllib.request.Request(url, headers={"User-Agent": net.USER_AGENT})
    for wait in _WAITS:
        reply = _ask(request, word, language)
        if not reply.refused:
            return reply
        time.sleep(wait)
    return _ask(request, word, language)


def _ask(request: urllib.request.Request, word: str, language: str) -> Reply:
    try:
        with net.open_url(request) as response:
            entries = json.loads(response.read().decode("utf-8")).get("entries") or []
    except urllib.error.HTTPError as e:
        if e.code == 429:
            error = "freedictionaryapi.com HTTP 429: too many requests. It allows 1,000 requests an hour"
            return Reply(word, language, error=error, refused=True)
        return Reply(word, language, error=f"freedictionaryapi.com HTTP {e.code}: {e.reason}")
    except urllib.error.URLError as e:
        return Reply(word, language, error=f"network error reaching freedictionaryapi.com: {e.reason}")
    except Exception as e:
        return Reply(word, language, error=f"unexpected error calling freedictionaryapi.com: {e!r}")
    error = None if entries else f"no dictionary entry found for '{word}' ({language})"
    return Reply(word, language, entries, error, True)


def _words(text: str) -> Set[str]:
    return set(re.findall(r"\w+", text.lower())) - _COMMON_WORDS


def _closest(entries: List[dict], meaning: str) -> List[dict]:
    """The entries whose definitions share the most words with `meaning`; all if none do."""
    wanted = _words(meaning)

    def shared(entry: dict) -> int:
        senses = entry.get("senses") or []
        return max((len(wanted & _words(sense.get("definition") or "")) for sense in senses), default=0)

    most = max(map(shared, entries), default=0)
    return [entry for entry in entries if shared(entry) == most]


def pick(reply: Reply, types: Collection[str], meaning: str = "") -> List[dict]:
    """The entries that fit what is known about the word, best first.

    `types` and `meaning` only narrow the choice: definitions can come from another
    dictionary, which may use other names or another language.
    """
    # Names come last: "Essen" is a meal before it is a city.
    entries = sorted(reply.entries, key=lambda entry: entry.get("partOfSpeech") == "name")
    of_type = [entry for entry in entries if entry.get("partOfSpeech") in types]
    return _closest(of_type or entries, meaning)


def is_noun(reply: Reply, types: Collection[str], meaning: str = "") -> bool:
    """Whether the word is mainly a noun. `reply` needs to have entries."""
    return pick(reply, types, meaning)[0].get("partOfSpeech") == "noun"


def gender(reply: Reply, types: Collection[str], meaning: str = "") -> Tuple[Optional[str], Optional[str]]:
    """Returns (gender, error), e.g. ("neuter", None). Several genders are joined with "/".

    Only for words that are mainly nouns: French verbs and adjectives often have a rare
    use as a noun, such as "le manger". Only the senses are read, because the forms list
    related words such as diminutives, which can have another gender.
    """
    if reply.error:
        return None, reply.error
    nouns = [entry for entry in reply.entries if entry.get("partOfSpeech") == "noun"]
    if not nouns:
        return None, f"'{reply.word}' has a dictionary entry but isn't tagged as a noun ({reply.language})"
    if not is_noun(reply, types, meaning):
        return None, f"'{reply.word}' isn't mainly a noun ({reply.language})"
    # An entry without any gender doesn't help, however well its meaning fits.
    for ignored in (_SIDE_SENSES, set()):
        genders = {id(entry): _genders(entry, ignored) for entry in nouns}
        with_gender = [entry for entry in nouns if genders[id(entry)]]
        if with_gender:
            break
    else:
        return None, f"found a noun entry for '{reply.word}' but no gender tag was present ({reply.language})"
    found = [value for entry in _closest(with_gender, meaning) for value in genders[id(entry)]]
    return "/".join(dict.fromkeys(found)), None


def _genders(entry: dict, ignored: Set[str]) -> List[str]:
    senses = [sense.get("tags") or [] for sense in entry.get("senses") or []]
    tags = [tag for tags in senses if not ignored & set(tags) for tag in tags]
    return [tag for tag in dict.fromkeys(tags) if tag in _GENDER_TAGS]


def ipa(reply: Reply, types: Collection[str], meaning: str = "") -> Tuple[Optional[str], Optional[str]]:
    """Returns (pronunciation, error), e.g. ("[haʊ̯s]", None).

    Prefers the broad transcription, which Wiktionary puts between slashes, over the
    detailed one. Both are written in square brackets, as language textbooks do.
    """
    if reply.error:
        return None, reply.error
    for entry in pick(reply, types, meaning):
        texts = [p.get("text") or "" for p in entry.get("pronunciations") or [] if p.get("type") == "ipa"]
        # A leading hyphen marks only part of a word: "[-tn̩]".
        for pattern in (r"/([^/-][^/]*)/", r"\[([^\]-][^\]]*)\]"):
            for text in texts:
                match = re.search(pattern, text)
                if match:
                    return f"[{match.group(1)}]", None
    return None, f"no pronunciation listed for '{reply.word}' ({reply.language})"
