from helpers import make_note

from wordwise import misses, scan

FULL = {"Word": "Haus", "Frequency": "1", "Image": "<img src=x.jpg>", "Gender": "neuter"}


def add(col, **changes):
    note = make_note(col, **{**FULL, **changes})
    col.add_note(note, 1)
    return note.id


def config(profile, key="key"):
    return {"pexels_api_key": key, "pixabay_api_key": "", "profiles": [profile]}


def test_finds_only_notes_with_a_blank_target(col, profile):
    add(col)
    blank_frequency = add(col, Frequency="")
    blank_image = add(col, Image="<br>")
    blank_gender = add(col, Gender=" ")
    result = scan.find_incomplete_notes(col, config(profile), misses.Misses())
    assert result.note_ids == [blank_frequency, blank_image, blank_gender]
    assert result.image_lookups == 1
    assert result.blank_counts == {"Frequency": 1, "Image": 1, "Gender": 1}


def test_ignores_notes_without_a_word(col, profile):
    add(col, Word="<br>", Frequency="")
    assert scan.find_incomplete_notes(col, config(profile), misses.Misses()).note_ids == []


def test_ignores_gender_when_disabled(col, profile):
    profile["gender_field"] = ""
    add(col, Gender="")
    assert scan.find_incomplete_notes(col, config(profile), misses.Misses()).note_ids == []


def test_ignores_blank_images_without_an_api_key(col, profile):
    add(col, Image="")
    assert scan.find_incomplete_notes(col, config(profile, key=""), misses.Misses()).note_ids == []


def test_ignores_note_types_without_a_profile(col, profile):
    add(col, Frequency="")
    profile["note_type"] = "Deleted type"
    result = scan.find_incomplete_notes(col, config(profile), misses.Misses())
    assert result.note_ids == []
    assert result.problems == ['Note type "Deleted type" no longer exists']


def test_reports_renamed_fields(col, profile):
    add(col, Frequency="")
    profile["image_field"] = "Renamed"
    result = scan.find_incomplete_notes(col, config(profile), misses.Misses())
    assert result.note_ids == []
    assert result.problems == ['Note type "Test" has no field "Renamed"']
