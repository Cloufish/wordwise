import io
import json
import urllib.error
import urllib.parse

import pytest
from helpers import REPLIES

from wordwise import dictionary, net


def look_up(api, key):
    api["response"] = REPLIES[key.replace("pt-br", "pt")]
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
        ("it/uomo", "", "masculine"),
        ("pt/coração", "heart", "masculine"),
        ("nl/huis", "", "neuter"),
        ("pl/ręka", "", "feminine"),
        ("el/πόλη", "", "feminine"),
        # Arabic genders are listed with the vowelled spelling, not with the meanings.
        ("ar/كتاب", "book", "masculine"),
        ("ar/مدرسة", "school", "feminine"),
        ("ar/رجل", "man", "masculine"),
        ("ar/رجل", "limb", "feminine"),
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
        ("el/γράφω", set(), "[ˈɣra.fo]"),
        ("ko/학교", set(), "[ha̠k̚k͈jo]"),
        ("ja/学校", set(), "[ɡa̠k̚ko̞ː]"),
        # As spoken in Portugal, unless the profile says pt-br
        ("pt/falar", set(), "[fɐˈlaɾ]"),
        ("pt-br/falar", set(), "[faˈla(ʁ)]"),
        # Many dialects and varieties are listed: Mandarin, and Hanoi's for Vietnamese
        ("zh/學習", set(), "[ɕy̯ɛ³⁵ ɕi³⁵]"),
        ("vi/mèo", set(), "[mɛw˨˩]"),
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


def test_chinese_word_that_is_not_mandarin_has_no_ipa(api):
    entry = spoken("character", "/hɛːk̚³/")
    entry["pronunciations"][0]["tags"] = ["Cantonese", "Guangzhou"]
    api["response"] = {"entries": [entry]}
    assert dictionary.ipa(dictionary.look_up("喫", "zh"), set())[0] is None


@pytest.mark.parametrize(
    "key, meaning, expected",
    [
        ("zh/學習", "", "xuéxí"),
        ("zh/書", "", "shū"),
        ("zh/漂亮", "", "piàoliang"),
        ("zh/女兒", "", "nǚ'ér"),
        ("ar/كتاب", "", "كِتَاب"),
        ("ar/رجل", "man", "رَجُل"),
        ("ar/رجل", "limb", "رِجْل"),
        # Languages whose spelling shows how to read them
        ("de/Haus", "", ""),
        ("ko/학교", "", ""),
    ],
)
def test_reading(api, key, meaning, expected):
    assert dictionary.reading(look_up(api, key), set(), meaning) == expected


def asked(api):
    """The words looked up in the dictionary."""
    return [urllib.parse.unquote(url.split("/")[-1]) for url in api["urls"] if "freedictionaryapi" in url]


def only(**replies):
    """A dictionary with nothing but these words."""
    return lambda word: replies.get(word, {"entries": []})


SCHOOL = """==Japanese==
{{ja-kanjitab|がく|こう|k1=がっ|yomi=goon,kanon}}
{{ja-pron|がっこう|acc=0|acc_ref=NHK,DJR|a=Ja-gakkō.oga}}
{{ja-noun|がっこう|hhira=がくかう|count=校}}
"""
TODAY = """==Chinese==
{{zh-pron|m=jīnrì}}

==Japanese==
{{ja-see|きょう}}

===Etymology 2===
{{ja-pron|こんにち|acc=1}}
{{ja-noun|こんにち}}

==Vietnamese==
"""


def test_kana_come_from_wiktionary(api):
    api["pages"]["学校"] = SCHOOL
    assert dictionary.reading(look_up(api, "ja/学校"), set()) == "がっこう"


def test_kana_need_to_fit_the_entry(api):
    api["pages"]["学校"] = "==Japanese==\n{{ja-pron|まなびや}}"
    assert dictionary.reading(look_up(api, "ja/学校"), set()) == ""


def test_simplified_chinese_is_looked_up_by_its_main_spelling(api):
    api["pages"]["学习"] = "==Chinese==\n{{zh-see|學習}}"
    api["response"] = only(學習=REPLIES["zh/學習"])
    reply = dictionary.look_up("学习", "zh")
    assert dictionary.reading(reply, set()) == "xuéxí"
    assert asked(api) == ["學習"]


def test_kana_are_looked_up_by_their_main_spelling(api):
    api["pages"]["たべる"] = "==Japanese==\n{{ja-see|食べる|喰べる}}"
    api["response"] = only(食べる=REPLIES["ja/食べる"])
    assert dictionary.ipa(dictionary.look_up("たべる", "ja"), set())[0] == "[ta̠be̞ɾɯ̟]"


def test_word_with_its_own_entries_and_another_main_spelling(api):
    # 今日 is read kyō in everyday speech. That is under its kana, and only konnichi under 今日.
    api["pages"]["今日"] = TODAY
    api["response"] = only(今日=REPLIES["ja/今日"], きょう=REPLIES["ja/きょう"])
    reply = dictionary.look_up("今日", "ja")
    assert asked(api) == ["きょう", "今日"]
    assert dictionary.reading(reply, set()) == "きょう"
    assert dictionary.reading(reply, set(), "nowadays") == "こんにち"


def test_word_wiktionary_does_not_have_is_still_looked_up(api):
    assert look_up(api, "zh/學習").entries


@pytest.mark.parametrize("status", [None, 503])
def test_failed_wiktionary_request_is_not_an_answer(api, status):
    offline = urllib.error.URLError("offline")
    api["pages"]["学习"] = urllib.error.HTTPError("http://x", status, "error", {}, None) if status else offline
    reply = dictionary.look_up("学习", "zh")
    assert reply.error and not reply.answered and not reply.refused


def test_busy_wiktionary_refuses(monkeypatch, api, clock):
    monkeypatch.setattr(dictionary, "time", clock)
    api["pages"]["学习"] = urllib.error.HTTPError("http://x", 429, "Too Many Requests", {}, None)
    assert dictionary.look_up("学习", "zh").refused


def test_shorter_spelling_is_tried_if_a_word_is_not_listed(api):
    api["response"] = only(mèo=REPLIES["vi/mèo"])
    assert dictionary.look_up("con mèo", "vi").entries
    assert asked(api) == ["con mèo", "mèo"]


def test_arabic_word_with_an_article(api):
    # The dictionary has الكتاب too: as a name of the Quran.
    quran = {"partOfSpeech": "name", "senses": [{"definition": "the Quran"}]}
    api["response"] = only(الكتاب={"entries": [quran]}, كتاب=REPLIES["ar/كتاب"])
    reply = dictionary.look_up("الكتاب", "ar")
    assert dictionary.gender(reply, set())[0] == "masculine"


def test_other_languages_take_one_request(api):
    look_up(api, "de/Haus")
    look_up(api, "el/πόλη")
    assert len(api["urls"]) == 2


def test_failed_request_is_not_an_answer(api):
    api["response"] = urllib.error.URLError("offline")
    reply = dictionary.look_up("Haus", "de")
    assert not reply.answered
    assert "network error" in dictionary.gender(reply, set())[1]
    assert "network error" in dictionary.ipa(reply, set())[1]
