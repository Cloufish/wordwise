import urllib.error

import pytest
from helpers import CFG, REPLIES, make_note

from wordwise import dictionary, fetcher, misses, translate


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
def test_failed_gender_request_keeps_existing_gender(col, profile, api, status, monkeypatch, clock):
    monkeypatch.setattr(dictionary, "time", clock)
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


@pytest.mark.parametrize(
    "key",
    ["word_field", "image_field", "gender_field", "image_search_field", "ipa_field", "forms_field_2", "sentence_field"],
)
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


ALL_FIELDS = {
    "ipa_field": "IPA",
    "forms_field_1": "Forms 1",
    "forms_field_2": "Forms 2",
    "forms_field_3": "Forms 3",
    "sentence_field": "Sentence",
    "translation_field": "Translation",
    "translation_language": "en",
    "image_search_field": "Definition",
}
FORMS = ("Forms 1", "Forms 2", "Forms 3")


@pytest.fixture
def full(profile):
    return {**profile, **ALL_FIELDS}


@pytest.fixture
def deepl(monkeypatch):
    """Fake translations; returns the list of requested ones."""
    asked = []

    def fake(sentence, source, target, key):
        asked.append((sentence, source, target))
        return translate.Translation("He goes < home.")

    monkeypatch.setattr(translate, "translate", fake)
    return asked


def forms(note):
    return [note[name] for name in FORMS]


def test_one_dictionary_request_fills_gender_ipa_and_forms(col, full, api):
    api["response"] = REPLIES["de/Haus"]
    note = make_note(col, Word="Haus", Definition="(n.) house")
    result = fetch(col, note, full)
    assert (note["Gender"], note["IPA"], forms(note)) == ("neuter", "[haʊ̯s]", ["Häuser", "", ""])
    assert result.gender_set and result.ipa_set and result.forms_set
    assert len(api["urls"]) == 1


def test_article_is_left_out_of_lookups_but_kept_on_the_card(col, full, api):
    note = make_note(col, Word="das <b>Haus</b>")
    fetch(col, note, full)
    assert api["urls"] == ["https://freedictionaryapi.com/api/v1/entries/de/Haus"]
    assert note["Frequency"] == "2"
    assert note["Word"] == "das <b>Haus</b>"


def test_gender_is_only_for_nouns(col, full, api):
    # The French dictionary also lists "être" as a noun: a being.
    api["response"] = REPLIES["fr/être"]
    full["gender_language"] = "fr"
    verb = make_note(col, Word="être", Definition="(v.) to be")
    result = fetch(col, verb, full)
    assert verb["Gender"] == "" and not result.gender_not_found
    assert forms(verb) == ["suis", "été", "serai"]
    noun = make_note(col, Word="être", Definition="(n.) being")
    fetch(col, noun, full)
    assert noun["Gender"] == "masculine"


def test_only_verbs_with_blank_gender_need_no_request(col, profile, api):
    profile["image_search_field"] = "Definition"
    fetch(col, make_note(col, Word="gehen", Definition="(v.) to go"), profile)
    assert api["urls"] == []


def test_forms_written_by_hand_are_kept(col, full, api):
    api["response"] = REPLIES["de/gehen"]
    note = make_note(col, Word="gehen", Forms_2="mine")
    assert not fetch(col, note, full).forms_set
    assert forms(note) == ["", "mine", ""]


def test_overwriting_replaces_all_forms_but_keeps_them_if_nothing_is_found(col, full, api):
    api["response"] = REPLIES["de/gut"]
    note = make_note(col, Word="gut", IPA="old", Forms_1="old", Forms_3="old")
    fetch(col, note, full, overwrite=True)
    assert forms(note) == ["besser", "am besten", ""]
    api["response"] = {"entries": []}
    fetch(col, note, full, overwrite=True)
    assert forms(note) == ["besser", "am besten", ""]
    assert note["IPA"] == "[ɡuːt]"


def test_forms_share_a_field_if_there_are_too_few(col, full, api):
    api["response"] = REPLIES["de/gehen"]
    full.update(forms_field_2="", forms_field_3="")
    note = make_note(col, Word="gehen")
    fetch(col, note, full)
    assert forms(note) == ["geht, ging, ist gegangen", "", ""]


def test_translates_the_sentence(col, full, deepl):
    note = make_note(col, Word="gehen", Sentence="Er <b>geht</b> nach Hause.")
    assert fetch(col, note, full).translation_set
    assert deepl == [("Er geht nach Hause.", "de", "en")]
    # Fields hold HTML.
    assert note["Translation"] == "He goes &lt; home."


def test_no_translation_without_a_sentence_or_over_an_existing_one(col, full, deepl):
    fetch(col, make_note(col, Word="gehen"), full)
    fetch(col, make_note(col, Word="gehen", Sentence="Er geht.", Translation="mine"), full)
    assert deepl == []


def test_sentence_card_without_a_word_is_translated(col, full, deepl, api):
    note = make_note(col, Sentence="Er geht.")
    result = fetch(col, note, full)
    assert result.translation_set and not result.skipped_no_word
    assert api["urls"] == [] and note["Image"] == ""


def test_frequency_and_translation_are_optional(col, profile):
    profile["frequency_field"] = ""
    note = make_note(col, Word="Haus", Sentence="Das Haus.")
    result = fetch(col, note, profile)
    assert result.gender_set
    assert not result.frequency_set and not result.frequency_not_found and not result.translation_error


def test_offline_dictionary_is_asked_once_per_note(col, full, api):
    api["response"] = urllib.error.URLError("offline")
    result = fetch(col, make_note(col, Word="Haus"), full)
    assert result.gender_error and result.ipa_error and result.forms_error
    assert len(api["urls"]) == 1


def in_language(profile, language, **fields):
    return {**profile, "gender_language": language, "ipa_field": "IPA", "forms_field_1": "Forms 1", **fields}


@pytest.mark.parametrize(
    "language, word, ipa",
    [
        ("zh", "學習", "xuéxí [ɕy̯ɛ³⁵ ɕi³⁵]"),
        ("ar", "كتاب", "كِتَاب [ki.taːb]"),
        # The word already has its reading.
        ("ar", "كِتَاب", "[ki.taːb]"),
        ("it", "l'uomo", "[ˈwɔ.mo]"),
    ],
)
def test_reading_comes_before_the_ipa(col, profile, api, language, word, ipa):
    api["response"] = lambda word: REPLIES[f"{language}/{word}"]
    note = make_note(col, Word=word)
    assert fetch(col, note, in_language(profile, language)).ipa_set
    assert note["IPA"] == ipa


def test_reading_without_ipa(col, profile, api):
    form = {"word": "شَمْس", "tags": ["canonical", "feminine"]}
    api["response"] = {"entries": [{"partOfSpeech": "noun", "forms": [form]}]}
    note = make_note(col, Word="شمس")
    result = fetch(col, note, in_language(profile, "ar"))
    assert result.ipa_set and not result.ipa_error
    assert note["IPA"] == "شَمْس"


@pytest.mark.parametrize("language", ["en", "ja", "ko", "vi", "zh"])
def test_languages_without_gender_are_not_searched_for_it(col, profile, api, language):
    note = make_note(col, Word="word")
    result = fetch(col, note, {**profile, "gender_language": language})
    assert api["urls"] == []
    assert not result.gender_not_found and not result.errors


@pytest.mark.parametrize("language", ["vi", "zh"])
def test_languages_without_inflection_are_not_searched_for_forms(col, profile, api, language):
    profile = {**profile, "gender_language": language, "forms_field_1": "Forms 1"}
    assert not fetch(col, make_note(col, Word="word"), profile).forms_not_found
    assert api["urls"] == []


def test_frequency_of_an_arabic_word_with_vowel_marks(col, profile, tmp_path):
    path = tmp_path / "ar.txt"
    path.write_text("في 900\nكتاب 50\n", encoding="utf-8")
    note = make_note(col, Word="كِتَاب")
    fetch(col, note, {**profile, "gender_language": "ar", "frequency_list_path": str(path)})
    assert note["Frequency"] == "2"
