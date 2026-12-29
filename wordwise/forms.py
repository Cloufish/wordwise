"""Picks a word's irregular forms from its dictionary entry.

- Verbs: all key forms, if any of them breaks the rules: "geht, ging, ist gegangen".
- Nouns: the plural. German plurals follow no single rule, so they always count.
- Adjectives and adverbs: only the forms that break the rules: "besser, am besten".

Telling irregular from regular takes rules for each language; see _RULES.
"""

from __future__ import annotations

import unicodedata
from typing import Callable, Collection, Dict, FrozenSet, List, NamedTuple, Optional, Set, Tuple

from . import dictionary


class Forms(NamedTuple):
    forms: List[str] = []
    error: Optional[str] = None
    # The word has no irregular forms, so there is no point in looking again.
    is_regular: bool = False


def _tags(*names: str) -> List[FrozenSet[str]]:
    """Sets of tags that name the same form, first choice first."""
    return [frozenset(name.split()) for name in names]


# A form's tags have to match exactly. That leaves out archaic or dialectal forms,
# because those have more tags.
_PLURAL = [_tags("plural")]
_COMPARISON = [_tags("comparative"), _tags("superlative")]
_PARTICIPLE = _tags("participle past")

Rule = Callable[[str], List[Set[str]]]


def _no_rule(word: str) -> List[Set[str]]:
    return [set(), set(), set()]


def _german_adjective(word: str) -> List[Set[str]]:
    stem = word[:-1] if word.endswith("e") else word
    return [{stem + "er"}, {f"am {stem}sten", f"am {stem}esten"}]


def _french_verb(word: str) -> List[Set[str]]:
    stem = word[:-2]
    if word.endswith("er"):
        return [{stem + "e"}, {stem + "é"}, {word + "ai"}]
    if word.endswith("ir"):
        return [{stem + "is"}, {stem + "i"}, {word + "ai"}]
    if word.endswith("re"):
        return [{stem + "s"}, {stem + "u"}, {word[:-1] + "ai"}]
    return _no_rule(word)


def _french_noun(word: str) -> List[Set[str]]:
    return [{word if word[-1] in "sxz" else word + "s"}]


def _french_adjective(word: str) -> List[Set[str]]:
    return [{word if word.endswith("e") else word + "e"}, *_french_noun(word), set(), set()]


def _english(word: str, ending: str) -> Set[str]:
    """Regular spellings with -ed, -er or -est: walked, hoped, tried, stopped."""
    if word.endswith("e"):
        return {word + ending[1:]}
    if word.endswith("y"):
        return {word + ending, word[:-1] + "i" + ending}
    return {word + ending, word + word[-1] + ending}


def _english_verb(word: str) -> List[Set[str]]:
    return [_english(word, "ed")] * 2


def _english_noun(word: str) -> List[Set[str]]:
    return [{word + "s", word + "es", word[:-1] + "ies"}]


def _english_adjective(word: str) -> List[Set[str]]:
    return [_english(word, "er") | {f"more {word}"}, _english(word, "est") | {f"most {word}"}]


def _spanish_verb(word: str) -> List[Set[str]]:
    stem = word[:-2]
    if word.endswith("ar"):
        return [{stem + "o"}, {stem + "é"}, {stem + "ado"}]
    if word.endswith(("er", "ir")):
        return [{stem + "o"}, {stem + "í"}, {stem + "ido"}]
    return _no_rule(word)


def _spanish_noun(word: str) -> List[Set[str]]:
    # canción, canciones: losing the accent is part of the rule.
    plain = "".join(c for c in unicodedata.normalize("NFD", word) if c != "\u0301")
    return [{word, word + "s", word + "es", unicodedata.normalize("NFC", plain) + "es"}]


def _spanish_adjective(word: str) -> List[Set[str]]:
    return [{f"más {word}"}]


# (language, word type) -> the forms to show, and the regular spellings of each.
_RULES: Dict[Tuple[str, str], Tuple[List[List[FrozenSet[str]]], Rule]] = {
    # Which German verbs are regular is in the dictionary.
    ("de", "verb"): ([_tags("present singular third-person"), _tags("past"), _PARTICIPLE], _no_rule),
    # A few nouns, such as Herz, only have their plural in the declension table.
    ("de", "noun"): ([_tags("plural", "definite nominative plural")], _no_rule),
    ("de", "adjective"): (_COMPARISON, _german_adjective),
    ("fr", "verb"): (
        [
            # The third person is for verbs such as falloir: il faut.
            _tags("first-person indicative present singular", "third-person indicative present singular"),
            _PARTICIPLE,
            _tags("first-person future indicative singular", "third-person future indicative singular"),
        ],
        _french_verb,
    ),
    ("fr", "noun"): (_PLURAL, _french_noun),
    ("fr", "adjective"): (
        [_tags("feminine"), _tags("masculine plural"), _tags("before-vowel masculine singular"), _tags("comparative")],
        _french_adjective,
    ),
    ("es", "verb"): (
        [_tags("first-person present singular"), _tags("first-person preterite singular"), _PARTICIPLE],
        _spanish_verb,
    ),
    ("es", "noun"): (_PLURAL, _spanish_noun),
    ("es", "adjective"): ([_tags("comparative")], _spanish_adjective),
    ("en", "verb"): ([_tags("past", "first-person past singular"), _PARTICIPLE], _english_verb),
    ("en", "noun"): (_PLURAL, _english_noun),
    ("en", "adjective"): (_COMPARISON, _english_adjective),
}
LANGUAGES = sorted({language for language, _ in _RULES})
_MAX_FORMS = 3


def find(reply: dictionary.Reply, types: Collection[str], meaning: str = "") -> Forms:
    if reply.language not in LANGUAGES:
        return Forms(error=f"irregular forms only work for {', '.join(LANGUAGES)}, not {reply.language}")
    if reply.error:
        return Forms(error=reply.error)
    for entry in dictionary.pick(reply, types, meaning):
        kind = "adjective" if entry.get("partOfSpeech") == "adverb" else entry.get("partOfSpeech")
        if (reply.language, kind) not in _RULES:
            continue
        slots, rule = _RULES[reply.language, kind]
        found = [_form(entry, alternatives) for alternatives in slots]
        if not any(found):
            continue
        regular = rule(reply.word)
        if kind == "verb":
            forms = [] if _is_regular_verb(reply.language, entry, found, regular) else _with_auxiliary(entry, found)
        else:
            forms = [form for form, usual in zip(found, regular) if form and form != reply.word and form not in usual]
        if forms:
            return Forms(forms[:_MAX_FORMS])
        return Forms(error=f"'{reply.word}' is regular ({reply.language})", is_regular=True)
    return Forms(error=f"no inflected forms listed for '{reply.word}' ({reply.language})")


def _form(entry: dict, alternatives: List[FrozenSet[str]]) -> str:
    for tags in alternatives:
        for form in entry.get("forms") or []:
            # Forms that don't exist are listed as "-".
            if tags == set(form.get("tags") or []) and form.get("word", "-") != "-":
                return form["word"]
    return ""


def _is_regular_verb(language: str, entry: dict, found: List[str], regular: List[Set[str]]) -> bool:
    if language == "de":
        # "weak", as opposed to "strong", "irregular weak" and others
        return {form["word"] for form in entry["forms"] if "table-tags" in form["tags"]} == {"weak"}
    return all(form in usual for form, usual in zip(found, regular) if form)


def _with_auxiliary(entry: dict, found: List[str]) -> List[str]:
    """Mark verbs that form the perfect with "to be": gegangen -> ist gegangen."""
    listed = {form["word"] for form in entry["forms"]}
    auxiliaries = {form["word"] for form in entry["forms"] if "auxiliary" in form["tags"]}
    if "sein" in auxiliaries:
        found = [*found[:2], found[2] and ("hat/ist " if "haben" in auxiliaries else "ist ") + found[2]]
    elif "être + past participle" in listed:
        found = [found[0], found[1] and "est " + found[1], *found[2:]]
    return [form for form in found if form]
