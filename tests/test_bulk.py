import urllib.error

import pytest
from helpers import CFG, REPLIES, WRONG_PIXABAY_KEY, make_note, most_in_an_hour

from wordwise import bulk, dictionary, forvo, misses, translate

KEYS = {**CFG, "pixabay_api_key": "key"}
ONLY_PIXABAY = {**KEYS, "pexels_api_key": ""}


@pytest.fixture(autouse=True)
def fast_clock(monkeypatch, clock):
    monkeypatch.setattr(bulk, "time", clock)


@pytest.fixture
def notes(col):
    def add(count, **values):
        added = [make_note(col, **{"Word": "Haus", **values}) for _ in range(count)]
        for note in added:
            col.add_note(note, 1)
        return [note.id for note in added]

    return add


@pytest.fixture
def run(col, profile):
    def run(note_ids, cfg=KEYS, overwrite=False, progress=lambda *args: None, want_cancel=lambda: False, **changes):
        cfg = {**cfg, "profiles": [{**profile, **changes}]}
        return bulk.run(col, note_ids, cfg, overwrite, misses.Misses(), progress, want_cancel)

    return run


def filled(col, note_ids, field):
    return sum(col.get_note(note_id)[field] != "" for note_id in note_ids)


def test_one_undo_reverts_the_whole_run(col, notes, run):
    ids = notes(40)
    assert run(ids).notes_touched == 40
    assert filled(col, ids, "Frequency") == 40
    col.undo()
    assert filled(col, ids, "Frequency") == 0
    assert len(col.find_notes("")) == 40


def test_undo_keeps_a_note_that_another_program_added_meanwhile(col, notes, run):
    ids = notes(10)

    def add_note_halfway(label, value, total):
        if value == 5:
            col.add_note(make_note(col, Word="added by VocabSieve"), 1)

    run(ids, progress=add_note_halfway)
    col.undo()
    assert filled(col, ids, "Frequency") < 10
    assert len(col.find_notes("VocabSieve")) == 1


def test_run_without_changes_adds_no_undo_step(col, notes, run):
    ids = notes(3, Frequency="1", Image="x", Gender="neuter")
    before = col.undo_status().last_step
    assert run(ids).notes_touched == 0
    assert col.undo_status().last_step == before


def test_large_run_gets_every_image_without_exceeding_the_limit(col, notes, run, sites):
    ids = notes(400)
    summary = run(ids)
    assert filled(col, ids, "Image") == summary.updated_image == 400
    assert (summary.notes_touched, summary.images_left) == (400, 0)
    assert most_in_an_hour(sites.pexels_searches) <= 180
    assert sites.pixabay_searches == []


def test_large_run_with_only_a_pixabay_key_also_waits_for_the_limit(col, notes, run, sites):
    ids = notes(400)
    labels = []
    summary = run(ids, cfg=ONLY_PIXABAY, progress=lambda label, *args: labels.append(label))
    assert filled(col, ids, "Image") == summary.updated_image == 400
    assert most_in_an_hour(sites.pixabay_searches) <= 180
    waiting = [label for label in labels if "waiting" in label]
    assert waiting and all("Pixabay" in label and "Pexels" not in label for label in waiting)


def test_everything_else_is_filled_before_waiting_for_images(col, notes, run, sites):
    ids = notes(200)
    frequencies_when_waiting = []

    def progress(label, value, total):
        if "waiting" in label and not frequencies_when_waiting:
            frequencies_when_waiting.append(filled(col, ids, "Frequency"))

    run(ids, progress=progress)
    assert frequencies_when_waiting == [200]


def test_waiting_can_be_cancelled(col, notes, run, sites, clock):
    ids = notes(200)
    waiting = []
    summary = run(ids, progress=lambda label, *args: "waiting" in label and waiting.append(1), want_cancel=lambda: bool(waiting))
    assert summary.images_left == 20 and not summary.cancelled
    assert filled(col, ids, "Image") == 180
    assert clock.slept < 300


def test_images_stop_when_pexels_refuses(col, notes, run, sites):
    sites.pexels = 429
    ids = notes(10)
    summary = run(ids)
    assert summary.images_stopped and "429" in summary.last_image_error
    assert summary.image_site == "Pexels"
    assert len(sites.pexels_searches) == 1 and len(sites.pixabay_searches) == 1
    assert filled(col, ids, "Frequency") == 10


def test_pexels_goes_on_when_pixabay_refuses(notes, run, sites):
    sites.pexels, sites.pixabay = {"photos": []}, 429
    summary = run(notes(1, Word="a") + notes(1, Word="b") + notes(1, Word="c"))
    assert not summary.images_stopped
    assert len(sites.pexels_searches) == 3 and len(sites.pixabay_searches) == 1


def test_error_of_a_refused_pixabay_key_is_kept(notes, run, sites):
    sites.pexels, sites.pixabay = {"photos": []}, WRONG_PIXABAY_KEY
    summary = run(notes(1, Word="a") + notes(1, Word="b"))
    assert len(sites.pixabay_searches) == 1
    assert "Invalid or missing API key" in summary.last_image_error


@pytest.mark.parametrize("reply", [WRONG_PIXABAY_KEY, 429])
def test_images_stop_when_pixabay_refuses_and_is_the_only_site(col, notes, run, sites, reply):
    sites.pixabay = reply
    ids = notes(10)
    summary = run(ids, cfg=ONLY_PIXABAY)
    assert summary.images_stopped and summary.image_site == "Pixabay"
    assert str(reply if reply == 429 else 400) in summary.last_image_error
    assert "Pexels" not in summary.last_image_error
    assert len(sites.pixabay_searches) == 1
    assert filled(col, ids, "Frequency") == 10


def test_forvo_is_not_asked_again_after_refusing(notes, run, monkeypatch):
    asked = []
    refusal = forvo.Pronunciation(error="Limit/day reached.", rejected=True)
    monkeypatch.setattr(forvo, "search_and_download", lambda *args: asked.append(args) or refusal)
    summary = run(notes(5), audio_field="Audio", audio_language="de")
    assert len(asked) == 1
    assert summary.audio_stopped and summary.last_audio_error == "Limit/day reached."
    assert summary.updated_frequency == 5


def test_cancelling_keeps_the_notes_filled_so_far(col, notes, run):
    ids = notes(10)
    steps = []
    summary = run(ids, progress=lambda *args: steps.append(1), want_cancel=lambda: len(steps) == 4)
    assert summary.cancelled and summary.notes_processed == 4
    assert filled(col, ids, "Frequency") == 4


def test_counts_notes_it_cannot_fill(notes, run):
    assert run(notes(2, Word="")).skipped_no_word == 2
    assert run(notes(2), note_type="Other").skipped_no_profile == 2
    summary = run(notes(2), image_field="Renamed")
    assert summary.skipped_missing_fields == 2 and "Renamed" in summary.last_missing_field


SENTENCES = {"sentence_field": "Sentence", "translation_field": "Translation", "translation_language": "en"}


def test_deepl_is_not_asked_again_after_refusing(notes, run, monkeypatch):
    asked = []
    refusal = translate.Translation(error="DeepL HTTP 456: used up", refused=True)
    monkeypatch.setattr(translate, "translate", lambda *args: asked.append(args) or refusal)
    summary = run(notes(5, Sentence="Das Haus."), **SENTENCES)
    assert len(asked) == 1
    assert summary.translation_stopped and summary.last_translation_error == "DeepL HTTP 456: used up"
    assert summary.updated_frequency == 5


def test_counts_what_the_new_fields_got(notes, run, monkeypatch, api):
    monkeypatch.setattr(translate, "translate", lambda *args: translate.Translation("The house."))
    api["response"] = REPLIES["de/Haus"]
    ids = notes(2, Sentence="Das Haus.")
    summary = run(ids, ipa_field="IPA", forms_field_1="Forms 1", **SENTENCES)
    assert (summary.updated_ipa, summary.updated_forms, summary.updated_translation) == (2, 2, 2)
    assert summary.notes_touched == 2


def test_counts_what_the_dictionary_does_not_have(notes, run, api):
    api["response"] = {"entries": []}
    summary = run(notes(1), ipa_field="IPA", forms_field_1="Forms 1")
    assert (summary.not_found_ipa, summary.not_found_forms) == (1, 1)
    assert "no dictionary entry" in summary.last_dictionary_error


def test_dictionary_is_not_asked_again_after_refusing(notes, run, api, monkeypatch, clock):
    monkeypatch.setattr(dictionary, "time", clock)
    api["response"] = urllib.error.HTTPError("http://x", 429, "Too Many Requests", {}, None)
    summary = run(notes(5), ipa_field="IPA", forms_field_1="Forms 1")
    assert len(api["urls"]) == 3  # One word, tried three times.
    assert summary.dictionary_stopped and "1,000 requests an hour" in summary.last_dictionary_error
    assert summary.updated_frequency == 5 and summary.updated_image == 5
