import urllib.error
from datetime import date

import pytest
from helpers import CFG, make_note

from wordwise import card_order, daily, dictionary, forvo, images, translate
from wordwise.misses import Misses

MONDAY, TUESDAY = date(2026, 12, 28), date(2026, 12, 29)
OFFLINE = urllib.error.URLError("no internet")


@pytest.fixture
def cfg(profile):
    return {**CFG, "profiles": [profile]}


@pytest.fixture
def add(col):
    def add(**values):
        note = make_note(col, **values)
        col.add_note(note, 1)
        return note.id

    return add


@pytest.fixture
def fetch(col, cfg):
    def fetch(want_cancel=lambda: False):
        misses = Misses()
        fetched = []
        prepared = daily.prepare(col, cfg, misses)
        return fetched, daily.fetch(col, prepared.notes, cfg, misses, fetched, want_cancel)

    return fetch


def test_is_due_once_a_day():
    assert daily.is_due("Me", MONDAY)
    daily.mark_done("Me", MONDAY)
    assert not daily.is_due("Me", MONDAY)
    assert daily.is_due("Me", TUESDAY)


def test_each_anki_profile_has_its_own_day():
    daily.mark_done("Me", MONDAY)
    assert daily.is_due("Somebody else", MONDAY)
    daily.mark_done("Somebody else", MONDAY)
    assert not daily.is_due("Me", MONDAY)


def test_newest_notes_come_first_and_a_day_has_a_maximum(col, cfg, add, monkeypatch):
    monkeypatch.setattr(daily, "MAX_NOTES", 2)
    ids = [add(Word="Haus") for _ in range(3)]
    prepared = daily.prepare(col, cfg, Misses())
    assert [note.id for note, _ in prepared.notes] == [ids[2], ids[1]]


def test_nothing_is_saved_while_fetching(col, add, fetch):
    note_id = add(Word="Haus")
    fetched, _ = fetch()
    assert col.get_note(note_id)["Frequency"] == ""
    assert daily.save(col, fetched).count == 1
    note = col.get_note(note_id)
    assert (note["Frequency"], note["Gender"]) == ("2", "neuter")
    assert note["Image"].startswith("<img ")


def test_one_undo_reverts_the_daily_fill(col, add, fetch):
    ids = [add(Word="Haus") for _ in range(40)]
    fetched, _ = fetch()
    changes = daily.save(col, fetched).changes
    assert changes.note_text
    col.undo()
    assert {col.get_note(note_id)["Frequency"] for note_id in ids} == {""}


def test_edits_made_while_fetching_are_kept(col, add, fetch):
    note_id = add(Word="Haus")
    fetched, _ = fetch()
    note = col.get_note(note_id)
    note["Frequency"], note["Definition"] = "mine", "typed meanwhile"
    col.update_note(note)
    daily.save(col, fetched)
    note = col.get_note(note_id)
    assert (note["Frequency"], note["Definition"], note["Gender"]) == ("mine", "typed meanwhile", "neuter")


def test_results_for_a_word_changed_meanwhile_are_dropped(col, add, fetch):
    note_id = add(Word="Haus")
    fetched, _ = fetch()
    note = col.get_note(note_id)
    note["Word"] = "Baum"
    col.update_note(note)
    assert daily.save(col, fetched).count == 0
    assert col.get_note(note_id)["Gender"] == ""


def test_note_deleted_meanwhile_is_ignored(col, add, fetch):
    deleted, kept = add(Word="Haus"), add(Word="Haus")
    fetched, _ = fetch()
    col.remove_notes([deleted])
    assert daily.save(col, fetched).count == 1
    assert col.get_note(kept)["Gender"] == "neuter"


def test_saving_nothing_adds_no_undo_step(col, add):
    add(Word="Haus")
    before = col.undo_status().last_step
    assert daily.save(col, []).count == 0
    assert col.undo_status().last_step == before


def test_cancelling_keeps_what_was_fetched_so_far(col, add, fetch):
    for _ in range(5):
        add(Word="Haus")
    calls = iter([False, False, True])
    fetched, _ = fetch(want_cancel=lambda: next(calls))
    assert daily.save(col, fetched).count == 2


def test_images_over_the_hourly_limit_are_left_without_waiting(col, add, fetch, sites, clock):
    for _ in range(200):
        add(Word="Haus")
    started = clock.now
    fetched, _ = fetch()
    daily.save(col, fetched)
    assert len(col.find_notes("Image:_*")) == 180
    assert len(col.find_notes("Frequency:_*")) == 200
    assert clock.now - started < 3600
    assert sites.pixabay_searches == []


def test_images_over_the_limit_are_also_left_with_only_a_pixabay_key(col, add, fetch, cfg, sites, clock):
    cfg.update(pexels_api_key="", pixabay_api_key="key")
    for _ in range(200):
        add(Word="Haus")
    started = clock.now
    fetched, _ = fetch()
    daily.save(col, fetched)
    assert len(col.find_notes("Image:_*")) == len(sites.pixabay_searches) == 180
    assert clock.now - started < 3600


def test_gives_up_soon_without_internet(add, fetch, api, monkeypatch):
    for _ in range(10):
        add(Word="Haus")
    api["response"] = OFFLINE
    monkeypatch.setattr(
        images, "search_and_download", lambda *args: images.ImageResult(error="network error reaching Pexels: x")
    )
    fetched, outcome = fetch()
    assert outcome.offline
    assert len(fetched) == 3  # Frequencies need no internet.


def test_goes_on_when_only_one_site_is_unreachable(add, fetch, api):
    for _ in range(10):
        add(Word="Haus")
    api["response"] = OFFLINE
    fetched, outcome = fetch()
    assert not outcome.offline
    assert len(fetched) == 10


def test_message_counts_the_notes():
    outcome = daily.Outcome()
    assert daily.message(1, outcome, []) == "Wordwise filled 1 note."
    assert daily.message(12, outcome, []) == "Wordwise filled 12 notes."
    assert daily.message(0, outcome, []) == ""


def test_message_reports_what_needs_attention(add, fetch, monkeypatch):
    add(Word="Haus")
    refused = images.ImageResult(error="Pexels search HTTP 401: bad key", refused_by=["pexels"])
    monkeypatch.setattr(images, "search_and_download", lambda *args: refused)
    _, outcome = fetch()
    text = daily.message(1, outcome, ['Note type "X" no longer exists'])
    assert "Pexels search HTTP 401: bad key" in text
    assert 'Note type "X" no longer exists' in text


def test_message_reports_refused_pronunciations(add, fetch, cfg, monkeypatch):
    cfg["forvo_api_key"] = "key"
    cfg["profiles"][0].update(audio_field="Audio", audio_language="de")
    add(Word="Haus")
    refused = forvo.Pronunciation(error="Forvo HTTP 400: bad key", rejected=True)
    monkeypatch.setattr(forvo, "search_and_download", lambda *args: refused)
    _, outcome = fetch()
    assert "Forvo HTTP 400: bad key" in daily.message(0, outcome, [])


def test_translation_of_a_sentence_changed_meanwhile_is_dropped(col, add, fetch, cfg, monkeypatch):
    cfg["deepl_api_key"] = "key"
    cfg["profiles"][0].update(sentence_field="Sentence", translation_field="Translation", translation_language="en")
    monkeypatch.setattr(translate, "translate", lambda *args: translate.Translation("The house."))
    kept, changed = add(Word="Haus", Sentence="Das Haus."), add(Word="Haus", Sentence="Das Haus.")
    fetched, _ = fetch()
    note = col.get_note(changed)
    note["Sentence"] = "Mein Haus."
    col.update_note(note)
    assert daily.save(col, fetched).count == 1
    assert col.get_note(kept)["Translation"] == "The house."
    assert col.get_note(changed)["Translation"] == ""


def test_message_reports_refused_translations(add, fetch, cfg, monkeypatch):
    cfg["deepl_api_key"] = "key"
    cfg["profiles"][0].update(sentence_field="Sentence", translation_field="Translation", translation_language="en")
    add(Word="Haus", Sentence="Das Haus.")
    refused = translate.Translation(error="DeepL HTTP 403: bad key", refused=True)
    monkeypatch.setattr(translate, "translate", lambda *args: refused)
    _, outcome = fetch()
    assert "DeepL HTTP 403: bad key" in daily.message(0, outcome, [])


def test_message_reports_the_dictionary_limit(add, fetch, api, monkeypatch, clock):
    monkeypatch.setattr(dictionary, "time", clock)
    api["response"] = urllib.error.HTTPError("http://x", 429, "Too Many Requests", {}, None)
    add(Word="Haus")
    _, outcome = fetch()
    assert "1,000 requests an hour" in daily.message(1, outcome, [])


def test_message_after_sorting():
    planned = card_order.Plan(queues=[[1, 2]], card_count=2)
    assert daily.sorted_message(planned) == "Wordwise sorted your new cards by frequency."


def test_message_after_sorting_mentions_numbers_that_do_not_fit():
    """They can be old word counts, which put rare words first."""
    planned = card_order.Plan(queues=[[1, 2]], card_count=2, differing=2, example=("Haus", 26943, 301))
    text = daily.sorted_message(planned)
    assert '"Haus" has 26943 instead of 301' in text
    assert "Sort New Cards by Frequency" in text
