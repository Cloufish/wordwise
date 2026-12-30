import pytest

from wordwise import examples, languages

PROFILE = {
    "word_field": "Word",
    "image_search_field": "Definition",
    "sentence_field": "Sentence",
    "frequency_field": "Frequency",
    "image_field": "Image",
    "gender_field": "Gender",
    "gender_language": "de",
    "ipa_field": "IPA",
    "forms_field_1": "Forms 1",
    "forms_field_2": "Forms 2",
    "forms_field_3": "Forms 3",
    "audio_field": "Audio",
    "translation_field": "Translation",
    "translation_language": "en",
    "frequency_list_path": "",
}


def content(**changes):
    return examples.content({**PROFILE, **changes})


@pytest.mark.parametrize("code", languages.KNOWN)
def test_every_language_has_an_example_that_fits_it(code):
    example, language = examples.KNOWN[code], languages.KNOWN[code]
    before, word, after = examples.split_sentence(example.sentence)
    assert word and (before or after)
    assert example.ipa and example.definition and example.letter
    assert bool(example.forms) <= language.has_forms
    assert bool(example.gender) <= language.has_gender
    assert bool(example.translation) == (code != "en")


def test_shows_what_ends_up_in_each_field():
    shown = content()
    assert shown["word_field"] == "der Leuchtturm"
    assert shown["gender_field"] == "masculine"
    assert shown["forms_field_1"] == "Leuchttürme"
    assert shown["translation_field"] == "The lighthouse shows the ships the way."
    assert shown["audio_field"]


def test_leaves_out_fields_that_are_not_used():
    shown = content(gender_field="", ipa_field="", sentence_field="", translation_field="", audio_field="")
    assert not {"gender_field", "ipa_field", "sentence_field", "translation_field", "audio_field"} & set(shown)


def test_leaves_out_what_the_language_does_not_have():
    shown = content(gender_language="zh")
    assert "gender_field" not in shown
    assert not any(key.startswith("forms") for key in shown)
    assert shown["ipa_field"].startswith("xuéxí")


def test_spreads_the_irregular_forms_over_the_chosen_fields():
    shown = content(gender_language="ja", forms_field_3="")
    assert (shown["forms_field_1"], shown["forms_field_2"]) == ("食べます", "食べて, 食べない")


def test_image_is_searched_with_the_definition_or_else_the_word():
    assert content()["image_field"] == "Photo of “lighthouse”"
    assert content(image_search_field="")["image_field"] == "Photo of “der Leuchtturm”"


def test_arabic_images_need_a_definition():
    assert content(gender_language="ar")["image_field"] == "Photo of “book”"
    assert content(gender_language="ar", image_search_field="")["image_field"] == "No photo without a definition"


def test_frequency_comes_from_the_chosen_list(tmp_path):
    words = tmp_path / "de.txt"
    words.write_text("und 500\nLeuchtturm 3\n", encoding="utf-8")
    assert content(frequency_list_path=str(words))["frequency_field"] == "2"
    assert content()["frequency_field"] == "Choose a frequency list"
    assert content(frequency_list_path=str(tmp_path / "gone.txt"))["frequency_field"] == "Can’t read the frequency list"
    words.write_text("und 500\n", encoding="utf-8")
    other = tmp_path / "other.txt"
    other.write_text("und 500\n", encoding="utf-8")
    assert content(frequency_list_path=str(other))["frequency_field"] == "Not in the frequency list"


def test_translation_into_another_language_is_only_described():
    assert content(translation_language="pl")["translation_field"] == "The sentence in Polish"
    assert content(translation_language="en-gb")["translation_field"].startswith("The lighthouse")


def test_no_translation_without_a_sentence():
    assert "translation_field" not in content(sentence_field="")


def test_an_unknown_language_shows_the_kind_of_content():
    shown = content(gender_language="sv")
    assert (shown["word_field"], shown["ipa_field"]) == ("Word", "[IPA]")


def test_a_region_uses_the_example_of_its_language():
    assert examples.get("de-at") is examples.KNOWN["de"]


def test_two_uses_of_one_field_do_not_break_the_example():
    assert content(image_search_field="Word", gender_field="Word")["word_field"] == "der Leuchtturm"


def test_split_sentence_without_a_marked_word():
    assert examples.split_sentence("Just text.") == ("Just text.", "", "")
