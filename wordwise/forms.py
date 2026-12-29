"""Picks a word's irregular forms from its dictionary entry.

- Verbs: all key forms, if any of them breaks the rules: "geht, ging, ist gegangen".
- Nouns: the plural.
- Adjectives and adverbs: only the forms that break the rules: "besser, am besten".

Telling irregular from regular takes rules for each language; see _RULES. Where a form
follows no single rule, such as German plurals or Polish verbs, it always counts.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Callable, Collection, Dict, FrozenSet, List, NamedTuple, Optional, Set, Tuple

from . import dictionary, languages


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


def _without_accents(word: str) -> str:
    """Leaves out marks for the stress, but not the ones of letters such as ñ, ç and ã."""
    plain = "".join(c for c in unicodedata.normalize("NFD", word) if c not in "\u0300\u0301\u0302")
    return unicodedata.normalize("NFC", plain)


def _german_adjective(word: str) -> List[Set[str]]:
    stem = word[:-1] if word.endswith("e") else word
    return [{stem + "er"}, {f"am {stem}sten", f"am {stem}esten"}]


def _dutch_adjective(word: str) -> List[Set[str]]:
    # groot, groter: one vowel is enough in an open syllable. dik, dikker: two consonants if it's short.
    stems = {word, word + word[-1], re.sub(r"([aeou])\1(?=[^aeiou]$)", r"\1", word)}
    # lief, liever and boos, bozer
    stems |= {stem[:-1] + {"f": "v", "s": "z"}[stem[-1]] for stem in stems if stem[-1] in "fs"}
    return [
        {stem + "er" for stem in stems} | {word + "der", f"meer {word}"},
        {word + "st", word + "t", f"meest {word}"},
    ]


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
    return [{word, word + "s", word + "es", _without_accents(word) + "es"}]


def _spanish_adjective(word: str) -> List[Set[str]]:
    return [{f"más {word}"}]


def _portuguese_verb(word: str) -> List[Set[str]]:
    stem = word[:-2]
    if word.endswith("ar"):
        return [{stem + "o"}, {stem + "ei"}, {stem + "ado"}]
    if word.endswith(("er", "ir")):
        return [{stem + "o"}, {stem + "i"}, {stem + "ido"}]
    return _no_rule(word)


def _portuguese_noun(word: str) -> List[Set[str]]:
    if word.endswith("ão"):
        return [set()]  # mãos, pães, corações
    if word.endswith("m"):
        return [{word[:-1] + "ns"}]
    if word.endswith("l"):
        # animal, animais; papel, papéis; difícil, difíceis
        accented = {"e": "é", "o": "ó"}.get(word[-2:-1], word[-2:-1])
        return [{word[:-1] + "is", word[:-2] + accented + "is", word[:-1] + "s", word[:-2] + "eis"}]
    return [{word, word + "s", _without_accents(word) + "es", word + "es"}]


def _portuguese_adjective(word: str) -> List[Set[str]]:
    feminine = {word, word + "a", _without_accents(word) + "a"}
    if word.endswith("o"):
        feminine = {word[:-1] + "a"}
    if word.endswith("ão"):
        feminine = {word[:-1], word[:-2] + "ona"}
    return [feminine, {f"mais {word}"}]


def _italian_verb(word: str) -> List[Set[str]]:
    if word.endswith("si"):
        present, participle, past = _italian_verb(word[:-2] + "e")
        return [{f"mi {form}" for form in present}, {form + "si" for form in participle}, {f"mi {form}" for form in past}]
    stem = word[:-3]
    if word.endswith("are"):
        return [{stem + "o"}, {stem + "ato"}, {stem + "ai"}]
    if word.endswith("ere"):
        return [{stem + "o"}, {stem + "uto"}, {stem + "ei", stem + "etti"}]
    if word.endswith("ire"):
        return [{stem + "o", stem + "isco"}, {stem + "ito"}, {stem + "ii"}]
    return _no_rule(word)


def _italian_noun(word: str) -> List[Set[str]]:
    stem = word[:-1]
    if word.endswith("o"):
        return [{stem + "i", stem + "hi", stem}]
    if word.endswith("a"):
        # problema, problemi: masculine
        return [{stem + "e", stem + "he", stem + "i", stem + "hi", stem[:-1] + "e"}]
    if word.endswith("e"):
        return [{stem + "i", word}]
    return [{word}]


def _italian_adjective(word: str) -> List[Set[str]]:
    return [{f"più {word}"}, {word[:-1] + "issimo", word[:-1] + "hissimo", word[:-1] + "issimamente"}]


def _polish_adjective(word: str) -> List[Set[str]]:
    return [{f"bardziej {word}"}]


def _greek_adjective(word: str) -> List[Set[str]]:
    stem = _without_accents(word)[:-2]
    return [{stem + "ότερος", stem + "ύτερος", f"πιο {word}"} if not word.endswith("άλος") else set()]


def _japanese_adjective(word: str) -> List[Set[str]]:
    return [{word[:-1] + "くて", word + "で"}]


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
    ("it", "verb"): (
        [_tags("first-person present singular"), _PARTICIPLE, _tags("first-person historic past singular")],
        _italian_verb,
    ),
    # uovo, uova: some nouns become feminine in the plural.
    ("it", "noun"): ([_tags("collective feminine plural", "plural", "feminine plural")], _italian_noun),
    ("it", "adjective"): (_COMPARISON, _italian_adjective),
    ("pt", "verb"): (
        [_tags("first-person present singular"), _tags("first-person preterite singular"), _PARTICIPLE],
        _portuguese_verb,
    ),
    ("pt", "noun"): (_PLURAL, _portuguese_noun),
    ("pt", "adjective"): ([_tags("feminine"), _tags("comparative")], _portuguese_adjective),
    ("nl", "verb"): (
        [_tags("present singular third-person"), _tags("past singular third-person"), _PARTICIPLE],
        _no_rule,
    ),
    ("nl", "noun"): (_PLURAL, _no_rule),
    ("nl", "adjective"): (_COMPARISON, _dutch_adjective),
    ("pl", "verb"): (
        [
            # Perfective verbs have no present: zrobię is the future.
            _tags("present singular", "first-person present singular", "future singular"),
            _tags("present singular third-person", "future singular third-person"),
            _tags("masculine past singular third-person"),
        ],
        _no_rule,
    ),
    ("pl", "noun"): ([_tags("nominative plural", "plural")], _no_rule),
    ("pl", "adjective"): ([_tags("comparative")], _polish_adjective),
    ("el", "verb"): (
        [
            _tags("past", "active first-person imperfect imperfective indicative informal singular"),
            _tags(
                "active first-person future indicative perfective singular",
                "first-person future indicative passive perfective singular",
            ),
        ],
        _no_rule,
    ),
    ("el", "noun"): (_PLURAL, _no_rule),
    ("el", "adjective"): ([_tags("comparative masculine nominative singular superlative", "comparative")], _greek_adjective),
    ("ar", "verb"): ([_tags("non-past"), _tags("noun-from-verb")], _no_rule),
    ("ar", "noun"): (_PLURAL, _no_rule),
    ("ar", "adjective"): ([_tags("common plural", "masculine plural", "plural"), _tags("elative")], _no_rule),
    ("ja", "verb"): ([_tags("formal"), _tags("conjunctive"), _tags("negative")], _no_rule),
    ("ja", "adjective"): ([_tags("conjunctive")], _japanese_adjective),
    # Which Korean verbs and adjectives are irregular is in the dictionary.
    **{
        ("ko", kind): (
            [
                _tags("indicative informal non-past polite"),
                _tags("indicative informal past polite"),
                _tags("sequential"),
            ],
            _no_rule,
        )
        for kind in ("verb", "adjective")
    },
}
# Languages in which only verbs and adjectives change.
_FIXED_NOUNS = ("ja", "ko")
LANGUAGES = sorted({language for language, _ in _RULES})
_MAX_FORMS = 3


def find(reply: dictionary.Reply, types: Collection[str], meaning: str = "") -> Forms:
    language = languages.base(reply.language)
    regular = Forms(error=f"'{reply.word}' is regular ({reply.language})", is_regular=True)
    if not languages.get(reply.language).has_forms:
        return regular
    if language not in LANGUAGES:
        return Forms(error=f"irregular forms only work for {', '.join(LANGUAGES)}, not {reply.language}")
    if reply.error:
        return Forms(error=reply.error)
    # Without a comparative, plural and so on, there is nothing special to say about these.
    may_lack_forms = {"adjective"} | ({"noun"} if language == "it" else set())
    lacking = ""
    for entry in dictionary.pick(reply, types, meaning):
        kind = "adjective" if entry.get("partOfSpeech") in ("adverb", "determiner") else entry.get("partOfSpeech")
        if (language, kind) not in _RULES:
            if language in _FIXED_NOUNS and kind == "noun":
                return regular
            continue
        if lacking and kind != lacking:
            continue  # "good" is mainly an adjective, even if there is a noun as well.
        slots, rule = _RULES[language, kind]
        found = [_form(language, entry, alternatives) for alternatives in slots]
        if not any(found):
            lacking = lacking or (kind if kind in may_lack_forms else "")
            continue
        usual = rule(reply.word)
        if kind == "verb" or language == "ko":
            forms = [] if _is_regular_verb(language, entry, found, usual) else _with_auxiliary(language, entry, found)
        elif (language, kind) == ("ar", "noun"):
            forms = _all_forms(entry, slots[0])
        else:
            forms = [form for form, rule_form in zip(found, usual) if form and form != reply.word and form not in rule_form]
        return Forms(forms[:_MAX_FORMS]) if forms else regular
    if lacking:
        return regular
    return Forms(error=f"no inflected forms listed for '{reply.word}' ({reply.language})")


def _all_forms(entry: dict, alternatives: List[FrozenSet[str]]) -> List[str]:
    """Every form with one of these sets of tags, first choice first."""
    listed = [(set(form.get("tags") or []), form.get("word") or "-") for form in entry.get("forms") or []]
    # Forms that don't exist are listed as "-".
    return list(dict.fromkeys(word for tags in alternatives for its_tags, word in listed if tags == its_tags and word != "-"))


def _form(language: str, entry: dict, alternatives: List[FrozenSet[str]]) -> str:
    form = next(iter(_all_forms(entry, alternatives)), "")
    if language == "it":
        # vàdo -> vado. Only an accent at the end belongs to the spelling: città.
        form = " ".join(_without_accents(part[:-1]) + part[-1] for part in form.split())
    return form


def _is_regular_verb(language: str, entry: dict, found: List[str], usual: List[Set[str]]) -> bool:
    kinds = {form["word"] for form in entry["forms"] if "table-tags" in form["tags"]}
    if language == "de":
        # "weak", as opposed to "strong", "irregular weak" and others
        return kinds == {"weak"}
    if language == "ko":
        return not any("irregular" in kind for kind in kinds)
    if language == "nl":
        # "weak" isn't enough, as that includes kopen, kocht, gekocht.
        present, past, participle = found
        return present.endswith("t") and past.endswith(("te", "de")) and participle.endswith(("t", "d"))
    return all(form in forms for form, forms in zip(found, usual) if form)


def _with_auxiliary(language: str, entry: dict, found: List[str]) -> List[str]:
    """Mark verbs that form the perfect with "to be": gegangen -> ist gegangen."""
    listed = {form["word"] for form in entry["forms"]}
    # "also auxiliary" is for rare uses.
    auxiliaries = {form["word"] for form in entry["forms"] if form["tags"] == ["auxiliary"]}
    if "sein" in auxiliaries:
        found = [*found[:2], found[2] and ("hat/ist " if "haben" in auxiliaries else "ist ") + found[2]]
    elif "être + past participle" in listed:
        found = [found[0], found[1] and "est " + found[1], *found[2:]]
    elif language == "it" and found[1].endswith("si"):
        found = [found[0], "si è " + found[1][:-2], *found[2:]]
    elif auxiliaries == {"èssere"}:
        found = [found[0], found[1] and "è " + found[1], *found[2:]]
    return [form for form in found if form]
