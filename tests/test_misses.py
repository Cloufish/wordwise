import copy
import urllib.error
from datetime import date

import pytest
from helpers import CFG, REPLIES, make_note

from wordwise import fetcher, forvo, images, misses, scan

NOT_A_NOUN = {"entries": [{"partOfSpeech": "verb"}]}


def on(monkeypatch, *day):
    monkeypatch.setattr(misses, "_today", lambda: date(*day))


def fetch(col, note, profile, search_again=False, cfg=CFG):
    return fetcher.fetch_for_note(col, note, profile, cfg, misses.Misses(search_again))


def scanned(col, profile, cfg=CFG):
    return scan.find_incomplete_notes(col, {**cfg, "profiles": [profile]}, misses.Misses())


def test_miss_is_remembered_after_a_restart():
    misses.Misses().add("audio:de:Haus")
    assert misses.Misses().is_known("audio:de:Haus")
    assert not misses.Misses().is_known("audio:de:Baum")


def test_miss_is_tried_again_after_30_days(monkeypatch):
    on(monkeypatch, 2027, 1, 1)
    misses.Misses().add("audio:de:Haus")
    on(monkeypatch, 2027, 1, 30)
    assert misses.Misses().is_known("audio:de:Haus")
    on(monkeypatch, 2027, 1, 31)
    assert not misses.Misses().is_known("audio:de:Haus")


def test_word_without_a_gender_is_looked_up_once(col, profile, api):
    api["response"] = NOT_A_NOUN
    assert fetch(col, make_note(col, Word="gehen"), profile).gender_not_found
    assert not fetch(col, make_note(col, Word="gehen"), profile).gender_not_found
    assert len(api["urls"]) == 1


def test_miss_only_covers_that_word_and_language(col, profile, api):
    api["response"] = NOT_A_NOUN
    fetch(col, make_note(col, Word="gehen"), profile)
    fetch(col, make_note(col, Word="laufen"), profile)
    fetch(col, make_note(col, Word="gehen"), {**profile, "gender_language": "nl"})
    assert len(api["urls"]) == 3


@pytest.mark.parametrize("status", [None, 503])
def test_failed_request_is_not_a_miss(col, profile, api, status):
    offline = urllib.error.URLError("offline")
    api["response"] = urllib.error.HTTPError("x", status, "", {}, None) if status else offline
    fetch(col, make_note(col, Word="Haus"), profile)
    fetch(col, make_note(col, Word="Haus"), profile)
    assert len(api["urls"]) == 2


def test_searching_again_repeats_a_known_miss_and_forgets_it_when_found(col, profile, api):
    found = api["response"]
    api["response"] = NOT_A_NOUN
    fetch(col, make_note(col, Word="Haus"), profile)
    api["response"] = found
    assert fetch(col, make_note(col, Word="Haus"), profile, search_again=True).gender_set
    assert fetch(col, make_note(col, Word="Haus"), profile).gender_set


@pytest.mark.parametrize("outcome, searches", [({"not_found": True}, 1), ({"error": "offline"}, 2)])
def test_image_is_only_a_miss_if_nothing_was_found(col, profile, monkeypatch, outcome, searches):
    queries = []
    monkeypatch.setattr(images, "search_and_download", lambda q, *k: queries.append(q) or images.ImageResult(**outcome))
    fetch(col, make_note(col, Word="Haus"), profile)
    fetch(col, make_note(col, Word="Haus"), profile)
    assert len(queries) == searches


def test_image_is_searched_again_with_another_meaning_or_provider(col, profile, monkeypatch):
    queries = []
    nothing = images.ImageResult(not_found=True)
    monkeypatch.setattr(images, "search_and_download", lambda q, *k: queries.append(q) or nothing)
    profile["image_search_field"] = "Definition"
    fetch(col, make_note(col, Word="Haus", Definition="house"), profile)
    fetch(col, make_note(col, Word="Haus", Definition="home"), profile)
    fetch(col, make_note(col, Word="Haus", Definition="home"), profile, cfg={**CFG, "pixabay_api_key": "new"})
    assert queries == ["house", "home", "home"]


@pytest.mark.parametrize(
    "pronunciation, requests",
    [
        (forvo.Pronunciation(error="none", not_found=True), 1),
        (forvo.Pronunciation(error="daily limit", rejected=True), 2),
    ],
)
def test_only_a_missing_pronunciation_is_a_miss(col, profile, monkeypatch, pronunciation, requests):
    asked = []
    monkeypatch.setattr(forvo, "search_and_download", lambda *args: asked.append(args) or pronunciation)
    profile = {**profile, "audio_field": "Audio", "audio_language": "de"}
    fetch(col, make_note(col, Word="Haus"), profile)
    fetch(col, make_note(col, Word="Haus"), profile)
    assert len(asked) == requests


@pytest.mark.parametrize(
    "reply, known_misses",
    [
        ({"entries": []}, 1),
        # Nothing is missing on a verb, so it isn't reported either.
        (NOT_A_NOUN, 0),
    ],
)
def test_scan_leaves_out_known_misses(col, profile, api, reply, known_misses):
    note = make_note(col, Word="gehen", Frequency="1", Image="x")
    col.add_note(note, 1)
    assert scanned(col, profile).note_ids == [note.id]
    api["response"] = reply
    fetch(col, note, profile)
    after = scanned(col, profile)
    assert (after.note_ids, after.blank_counts, after.known_misses) == ([], {}, known_misses)


def test_scan_leaves_out_words_that_are_not_in_the_frequency_list(col, profile):
    listed = make_note(col, Word="Haus", Image="x", Gender="neuter")
    col.add_note(listed, 1)
    col.add_note(make_note(col, Word="Baum", Image="x", Gender="masculine"), 1)
    result = scanned(col, profile)
    assert (result.note_ids, result.blank_counts, result.not_in_list) == ([listed.id], {"Frequency": 1}, 1)


def test_settled_lookups_are_never_repeated(monkeypatch):
    on(monkeypatch, 2027, 1, 1)
    misses.Misses().settle("forms:de:machen")
    on(monkeypatch, 2037, 1, 1)
    assert misses.Misses().is_known("forms:de:machen")
    assert misses.Misses().is_settled("forms:de:machen")
    assert not misses.Misses(search_again=True).is_known("forms:de:machen")


def test_words_without_ipa_or_irregular_forms_are_looked_up_once(col, profile, api):
    profile.update(gender_field="", ipa_field="IPA", forms_field_1="Forms 1")
    search = {**profile, "image_search_field": "Definition"}
    api["response"] = copy.deepcopy(REPLIES["de/machen"])
    api["response"]["entries"][0]["pronunciations"] = []
    first = fetch(col, make_note(col, Word="machen"), profile)
    assert first.ipa_not_found and first.forms_not_found
    second = fetch(col, make_note(col, Word="machen"), profile)
    assert not second.ipa_not_found and not second.forms_not_found
    assert len(api["urls"]) == 1
    # A definition added later can point to another entry, so it counts as another lookup.
    assert fetch(col, make_note(col, Word="machen", Definition="to do"), search).forms_not_found
    # Without irregular forms for good, but an IPA could still be added to the dictionary.
    assert misses.Misses().is_settled("forms:de:machen")
    assert not misses.Misses().is_settled("ipa:de:machen")


@pytest.mark.parametrize("key, definition", [("de/gehen", ""), ("de/machen", ""), ("fr/petit", "small")])
def test_dictionary_is_asked_only_once_about_words_that_are_not_nouns(col, profile, api, monkeypatch, key, definition):
    language, word = key.split("/")
    profile.update(gender_language=language, ipa_field="IPA", forms_field_1="Forms 1", image_search_field="Definition")
    api["response"] = REPLIES[key]
    note = make_note(col, Word=word, Definition=definition)
    col.add_note(note, 1)
    for month in range(1, 13):
        on(monkeypatch, 2027, month, 28)
        if scanned(col, profile).note_ids:
            fetch(col, note, profile)
            col.update_note(note)
    assert note["IPA"] and not note["Gender"]
    assert len(api["urls"]) == 1


def test_missing_gender_of_a_noun_is_tried_again(col, profile, api, monkeypatch):
    # Unlike the word type, a gender can still be added to the dictionary.
    api["response"] = {"entries": [{"partOfSpeech": "noun", "senses": [{"tags": []}]}]}
    on(monkeypatch, 2027, 1, 1)
    fetch(col, make_note(col, Word="Haus"), profile)
    on(monkeypatch, 2027, 3, 1)
    fetch(col, make_note(col, Word="Haus"), profile)
    assert len(api["urls"]) == 2
