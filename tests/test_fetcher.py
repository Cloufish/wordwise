import urllib.error

import pytest
from helpers import CFG, make_note

from wordwise import fetcher, misses

def fetch(col, note, profile, overwrite=False):
    return fetcher.fetch_for_note(col, note, profile, CFG, misses.Misses(), overwrite)


def test_fills_blank_fields(col, profile):
    note = make_note(col, Word="Haus")
    fetch(col, note, profile)
    assert note["Frequency"] == "2"
    # Newer Anki versions lowercase media filenames.
    assert note["Image"].lower().startswith('<img src="wordwise_haus_')
    assert note["Gender"] == "neuter"


def test_keeps_existing_values_unless_overwriting(col, profile):
    note = make_note(col, Word="Haus", Frequency="1", Image="x", Gender="feminine")
    fetch(col, note, profile)
    assert (note["Frequency"], note["Image"], note["Gender"]) == ("1", "x", "feminine")
    fetch(col, note, profile, overwrite=True)
    assert (note["Frequency"], note["Gender"]) == ("2", "neuter")


@pytest.mark.parametrize("word", ["<b>Haus</b>", "Haus&nbsp;", "<div>Haus</div>"])
def test_ignores_html_in_word_field(col, profile, api, word):
    note = make_note(col, Word=word)
    fetch(col, note, profile)
    assert note["Frequency"] == "2"
    assert api["urls"][-1].endswith("/de/Haus")
    assert note["Word"] == word


def test_markup_only_word_field_counts_as_empty(col, profile):
    assert fetch(col, make_note(col, Word="<br>"), profile).skipped_no_word


@pytest.mark.parametrize("status", [None, 429, 503])
def test_failed_gender_request_keeps_existing_gender(col, profile, api, status):
    if status is None:
        api["response"] = urllib.error.URLError("offline")
    else:
        api["response"] = urllib.error.HTTPError("http://x", status, "error", {}, None)
    note = make_note(col, Word="Haus", Gender="neuter")
    result = fetch(col, note, profile, overwrite=True)
    assert note["Gender"] == "neuter"
    assert result.gender_error


def test_confirmed_missing_gender_clears_stale_value(col, profile, api):
    api["response"] = {"entries": [{"partOfSpeech": "verb"}]}
    note = make_note(col, Word="gehen", Gender="neuter")
    assert fetch(col, note, profile, overwrite=True).gender_cleared
    assert note["Gender"] == ""


@pytest.mark.parametrize("key", ["word_field", "image_field", "gender_field", "image_search_field"])
def test_missing_field_is_reported_and_note_untouched(col, profile, key):
    profile[key] = "Renamed"
    note = make_note(col, Word="Haus")
    result = fetch(col, note, profile)
    assert result.missing_fields == ["Renamed"]
    assert note["Frequency"] == ""


@pytest.mark.parametrize("blank", ["<br>", "&nbsp;", "<div><br></div>"])
def test_invisible_markup_counts_as_blank(col, profile, blank):
    note = make_note(col, Word="Haus", Frequency=blank, Image=blank, Gender=blank)
    fetch(col, note, profile)
    assert note["Frequency"] == "2"
    assert note["Image"].startswith("<img")
    assert note["Gender"] == "neuter"


def test_existing_image_is_not_blank(col, profile):
    note = make_note(col, Word="Haus", Image='<img src="mine.jpg">')
    fetch(col, note, profile)
    assert note["Image"] == '<img src="mine.jpg">'
