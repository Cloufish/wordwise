import pytest

from wordwise import languages


@pytest.mark.parametrize(
    "entered, code",
    [
        ("Greek (el)", "el"),
        ("greek", "el"),
        ("el", "el"),
        (" EL ", "el"),
        ("Portuguese (Brazil) (pt-br)", "pt-br"),
        ("PT-BR", "pt-br"),
        # Wordwise doesn't know this one, but the dictionary does.
        ("sv", "sv"),
        ("", ""),
    ],
)
def test_language_can_be_chosen_or_typed(entered, code):
    assert languages.code_from(entered) == code


def test_every_language_is_listed_by_name():
    codes = {code.split("-")[0] for code in languages.KNOWN}
    assert codes == {"ar", "de", "el", "en", "es", "fr", "it", "ja", "ko", "nl", "pl", "pt", "vi", "zh"}
    assert all(languages.code_from(languages.label(code)) == code for code in languages.KNOWN)
    assert languages.label("sv") == "sv"


def test_region_only_matters_where_it_is_known():
    assert languages.base("pt-br") == "pt"
    assert languages.get("de-at").name == "German"
    assert languages.get("sv").has_gender


def test_remark_says_what_is_special_about_a_language():
    assert languages.remark("de") == ""
    assert languages.remark("en") == "English has no grammatical gender, so that field stays blank."
    assert languages.remark("ja") == (
        "The IPA field also gets the kana. Japanese has no grammatical gender, so that field stays blank."
    )
    assert "pinyin" in languages.remark("zh") and "irregular forms" in languages.remark("zh")
    assert languages.remark("ar") == "The IPA field also gets the spelling with vowel marks."
    assert languages.remark("sv") == ""
