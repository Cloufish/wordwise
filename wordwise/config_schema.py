"""Config read/write helpers for the Wordwise add-on."""

from __future__ import annotations

from typing import Optional, TypedDict

from aqt import mw

from . import dictionary


class Profile(TypedDict):
    # Optional: shown in the settings and in messages, to tell profiles apart.
    name: str
    note_type: str
    # Optional: ID of the deck this profile is limited to, including its sub-decks.
    # None means all decks. An ID rather than a name, so renaming is harmless.
    deck_id: Optional[int]
    word_field: str
    # The other fields are all optional: an empty string means "not used".
    frequency_field: str
    image_field: str
    # Only needed when frequency_field is set.
    frequency_list_path: str
    # The definition, ideally in English. Its first meaning is searched for images
    # (the providers return better results for English) instead of word_field. If it
    # names a word type, e.g. "(n.)", that picks the right dictionary entry.
    # Called "Definition field" in the settings.
    image_search_field: str
    # Field to write the noun's grammatical gender to.
    gender_field: str
    # Code (e.g. "de", "pt-br") of the language the words and sentences are in: one of
    # languages.KNOWN, or another ISO 639-1/639-3 code. The name dates from when only
    # the gender needed it.
    gender_language: str
    ipa_field: str
    # Fields for irregular forms, e.g. "geht", "ging" and "ist gegangen".
    forms_field_1: str
    forms_field_2: str
    forms_field_3: str
    # Field to translate, and the field to write the translation to.
    sentence_field: str
    translation_field: str
    # DeepL language code to translate to, e.g. "en".
    translation_language: str
    # Optional: field to write a [sound:...] tag with a Forvo pronunciation of
    # word_field to. Empty string means pronunciations are disabled.
    audio_field: str
    # Forvo language code, e.g. "de". Only meaningful when audio_field is set.
    audio_language: str


class Config(TypedDict):
    # Primary image source. Pixabay is used as a fallback when Pexels finds
    # nothing (missing key, no results, or a request error).
    pexels_api_key: str
    pixabay_api_key: str
    forvo_api_key: str
    deepl_api_key: str
    profiles: list
    # When True, fetching overwrites Frequency/Image fields that already have
    # content instead of skipping them.
    overwrite_existing: bool
    # When True, blank fields are filled once a day without asking.
    auto_fill: bool
    # When True, new cards are sorted by frequency after each of those daily fills.
    auto_sort: bool


def get_config() -> Config:
    cfg = mw.addonManager.getConfig(__name__.split(".")[0])
    if cfg is None:
        cfg = {"pexels_api_key": "", "pixabay_api_key": "", "profiles": []}
    cfg.setdefault("pexels_api_key", "")
    cfg.setdefault("pixabay_api_key", "")
    cfg.setdefault("forvo_api_key", "")
    cfg.setdefault("deepl_api_key", "")
    cfg.setdefault("profiles", [])
    cfg.setdefault("overwrite_existing", False)
    cfg.setdefault("auto_fill", False)
    cfg.setdefault("auto_sort", False)
    for profile in cfg["profiles"]:
        profile.setdefault("name", "")
        profile.setdefault("deck_id", None)
        profile.setdefault("image_search_field", "")
        profile.setdefault("gender_field", "")
        profile.setdefault("gender_language", dictionary.DEFAULT_LANGUAGE)
        for key in ("ipa_field", "forms_field_1", "forms_field_2", "forms_field_3", "sentence_field", "translation_field"):
            profile.setdefault(key, "")
        profile.setdefault("translation_language", "en")
        profile.setdefault("audio_field", "")
        profile.setdefault("audio_language", profile["gender_language"])
    return cfg


def write_config(cfg: Config) -> None:
    mw.addonManager.writeConfig(__name__.split(".")[0], cfg)
