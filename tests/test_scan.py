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


NEW = {"ipa_field": "IPA", "forms_field_1": "Forms 1", "forms_field_2": "Forms 2", "image_search_field": "Definition"}


def find(col, profile, **cfg):
    return scan.find_incomplete_notes(col, {**config(profile), **cfg}, misses.Misses())


def test_counts_forms_as_one_only_if_all_are_blank(col, profile):
    blank = add(col, IPA="x")
    add(col, IPA="x", Forms_1="Häuser")
    blank_ipa = add(col, Forms_2="Häuser")
    result = find(col, {**profile, **NEW})
    assert result.note_ids == [blank, blank_ipa]
    assert result.blank_counts == {"Forms 1, Forms 2": 1, "IPA": 1}


def test_gender_is_not_missing_on_other_word_types(col, profile):
    profile["image_search_field"] = "Definition"
    add(col, Word="gehen", Gender="", Definition="(v.) to go")
    noun = add(col, Gender="", Definition="(n.) house")
    unknown = add(col, Gender="", Definition="house")
    result = find(col, profile)
    assert result.note_ids == [noun, unknown]
    assert result.known_misses == 0


def test_regular_words_are_not_reported_as_missing_forms(col, profile):
    known = misses.Misses()
    add(col, Word="machen", IPA="x")
    known.settle("forms:de:machen")
    result = find(col, {**profile, **NEW})
    assert result.note_ids == [] and result.known_misses == 0


def test_translations_need_a_key_and_a_sentence(col, profile):
    profile.update(sentence_field="Sentence", translation_field="Translation")
    add(col)
    sentence = add(col, Sentence="Das Haus.")
    only_sentence = add(col, Word="", Frequency="", Sentence="Das <b>Haus</b>.")
    assert find(col, profile).note_ids == []
    result = find(col, profile, deepl_api_key="k")
    assert result.note_ids == [sentence, only_sentence]
    assert result.blank_counts == {"Translation": 2}
    assert result.translation_characters == 18


def test_frequency_is_optional(col, profile):
    profile["frequency_field"] = ""
    add(col, Frequency="")
    assert find(col, profile).note_ids == []


def test_gender_does_not_count_as_missing_in_languages_without_it(col, profile):
    add(col, Word="猫", Gender="")
    found = scan.find_incomplete_notes(col, config({**profile, "gender_language": "ja"}), misses.Misses())
    assert found.note_ids == []
