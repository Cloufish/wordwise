import io
import json
import urllib.error

import pytest
from helpers import REPLIES

from wordwise import dictionary, net


def look_up(api, key):
    api["response"] = REPLIES[key]
    language, word = key.split("/")
    return dictionary.look_up(word, language)


def noun(*tags):
    return {"partOfSpeech": "noun", "senses": [{"tags": list(tags)}]}


@pytest.mark.parametrize(
    "word, entries, expected",
    [
        ("See", [noun("masculine"), noun("feminine")], "masculine/feminine"),
        ("Band", [noun("neuter"), noun("masculine"), noun("feminine")], "neuter/masculine/feminine"),
        ("Leiter", [noun("feminine"), noun()], "feminine"),
        ("Laufen", [noun("neuter", "form of", "gerund")], "neuter"),
        ("Haus", [noun("neuter", "strong"), noun("neuter")], "neuter"),
        ("Essen", [{"partOfSpeech": "name", "senses": [{"tags": ["masculine"]}]}, noun("neuter")], "neuter"),
    ],
)
def test_lists_every_gender_of_the_noun_once(api, word, entries, expected):
    api["response"] = {"entries": entries}
    assert dictionary.gender(dictionary.look_up(word, "de"), set())[0] == expected


def test_noun_without_any_gender_is_reported(api):
    api["response"] = {"entries": [noun("plural"), noun()]}
    reply = dictionary.look_up("Leute", "de")
    value, error = dictionary.gender(reply, set())
    assert value is None and reply.answered
    assert "no gender" in error


@pytest.mark.parametrize(
    "key, meaning, expected",
    [
        ("de/See", "lake", "masculine"),
        ("de/See", "the sea", "feminine"),
        ("de/See", "jezioro", "masculine/feminine"),
        ("de/See", "", "masculine/feminine"),
        ("fr/livre", "book", "masculine"),
        # In football, "Hand" is short for the neuter "Handspiel".
        ("de/Hand", "", "feminine"),
    ],
)
def test_meaning_decides_between_genders(api, key, meaning, expected):
    assert dictionary.gender(look_up(api, key), set(), meaning)[0] == expected


@pytest.mark.parametrize(
    "key, types, meaning, expected",
    [
        # Also rare nouns: the food, a child, a being.
        ("fr/manger", set(), "", None),
        ("fr/petit", set(), "", None),
        ("fr/être", set(), "to be", None),
        # The definition says more than the dictionary's order.
        ("fr/manger", {"noun"}, "", "masculine"),
        ("fr/manger", {"verb", "noun"}, "to eat", None),
        ("fr/journal", set(), "newspaper", "masculine"),
        ("fr/phare", set(), "lighthouse", "masculine"),
        ("fr/petit", set(), "small", None),
        ("de/Essen", {"verb", "noun"}, "", "neuter"),
    ],
)
def test_words_that_are_mainly_something_else_get_no_gender(api, key, types, meaning, expected):
    assert dictionary.gender(look_up(api, key), types, meaning)[0] == expected


def test_busy_dictionary_is_asked_again(monkeypatch, api, clock):
    monkeypatch.setattr(dictionary, "time", clock)
    busy = urllib.error.HTTPError("http://x", 429, "Too Many Requests", {}, None)
    replies = iter([busy, busy, REPLIES["de/Haus"]])
    monkeypatch.setattr(net, "open_url", lambda request: reply_with(next(replies)))
    reply = dictionary.look_up("Haus", "de")
    assert reply.answered and not reply.refused
    assert clock.slept > 0


def test_dictionary_that_stays_busy_refuses(monkeypatch, api, clock):
    monkeypatch.setattr(dictionary, "time", clock)
    api["response"] = urllib.error.HTTPError("http://x", 429, "Too Many Requests", {}, None)
    reply = dictionary.look_up("Haus", "de")
    assert reply.refused and not reply.answered
    assert "1,000 requests an hour" in reply.error
    assert len(api["urls"]) == 3 and clock.slept < 15


def reply_with(content):
    if isinstance(content, Exception):
        raise content
    return io.BytesIO(json.dumps(content).encode())


@pytest.mark.parametrize(
    "key, types, expected",
    [
        # The broad transcription, in square brackets as on the note template's cards.
        ("fr/phare", {"noun"}, "[faʁ]"),
        ("de/gehen", set(), "[ˈɡeːən]"),
        ("de/Essen", set(), "[ˈɛsən]"),
        ("de/Haus", set(), "[haʊ̯s]"),
        ("de/See", set(), "[zeː]"),
        ("de/Leute", set(), "[ˈlɔɪ.tə]"),
        ("fr/prendre", {"verb"}, "[pʁɑ̃.dʁə]"),
    ],
)
def test_ipa(api, key, types, expected):
    assert dictionary.ipa(look_up(api, key), types) == (expected, None)


def spoken(part_of_speech, *texts, kind="ipa"):
    return {"partOfSpeech": part_of_speech, "pronunciations": [{"type": kind, "text": text} for text in texts]}


def test_ipa_of_the_word_type_in_the_definition(api):
    api["response"] = {"entries": [spoken("noun", "/fis/"), spoken("verb", "/fil/")]}
    reply = dictionary.look_up("fils", "fr")
    assert dictionary.ipa(reply, {"verb"})[0] == "[fil]"
    assert dictionary.ipa(reply, set())[0] == "[fis]"
    # The definition can name a type that the dictionary doesn't have.
    assert dictionary.ipa(reply, {"adverb"})[0] == "[fis]"


def test_word_without_usable_ipa_is_reported(api):
    api["response"] = {"entries": [spoken("noun", "[-tn̩]"), spoken("noun", "haus", kind="enpr"), {"partOfSpeech": "noun"}]}
    value, error = dictionary.ipa(dictionary.look_up("Haus", "de"), set())
    assert value is None
    assert "no pronunciation" in error


def test_failed_request_is_not_an_answer(api):
    api["response"] = urllib.error.URLError("offline")
    reply = dictionary.look_up("Haus", "de")
    assert not reply.answered
    assert "network error" in dictionary.gender(reply, set())[1]
    assert "network error" in dictionary.ipa(reply, set())[1]
