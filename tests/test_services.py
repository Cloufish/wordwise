from wordwise import services

NO_KEYS = {"pexels_api_key": "", "pixabay_api_key": "", "forvo_api_key": "", "deepl_api_key": ""}
GERMAN = {
    "name": "German", "note_type": "Test", "gender_language": "de", "image_field": "Image", "gender_field": "Gender",
}  # fmt: skip


def missing(profiles, **keys):
    return services.missing_keys(profiles, {**NO_KEYS, **keys})


def test_names_the_profiles_that_wait_for_a_key():
    spanish = {**GERMAN, "name": "", "gender_language": "es", "audio_field": "Audio"}
    assert missing([GERMAN, spanish]) == {"pixabay": ["German", "Spanish"], "forvo": ["Spanish"]}


def test_one_of_the_two_keys_is_enough_for_images():
    assert missing([GERMAN], pixabay_api_key="k") == {}
    assert missing([GERMAN], pexels_api_key="k") == {}


def test_nothing_is_missing_without_profiles_or_with_keys():
    assert missing([]) == {}
    assert missing([{**GERMAN, "translation_field": "T"}], pexels_api_key="k", deepl_api_key="k") == {}


def test_sentence_about_missing_keys():
    assert services.describe_missing({}) == ""
    # Pexels has paused new keys.
    assert services.describe_missing({"pixabay": ["German"]}) == "Images stay blank until you add a Pixabay key."
    assert (
        services.describe_missing({"pixabay": ["German"], "forvo": ["German"], "deepl": ["German"]})
        == "Images, pronunciations and translations stay blank until you add keys for Pixabay, Forvo and DeepL."
    )
