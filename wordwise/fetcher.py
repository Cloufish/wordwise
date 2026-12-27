"""Core fetch logic shared by the browser bulk action and the editor button."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List, Optional

from anki.notes import Note
from anki.utils import strip_html

from . import forvo, frequency, gender, images

# What Anki's editor can leave behind in a field that looks empty.
_INVISIBLE = re.compile(r"</?(?:br|div|p|span)\b[^>]*>|&nbsp;|\s", re.IGNORECASE)


def is_blank(value: str) -> bool:
    return not _INVISIBLE.sub("", value)


def plain_text(value: str) -> str:
    """Field content without formatting: "<b>Haus</b>&nbsp;" -> "Haus"."""
    return strip_html(value).strip()


def missing_fields(profile: dict, field_names) -> List[str]:
    """Fields the profile uses that the note type lacks (e.g. since renamed)."""
    keys = ("word_field", "frequency_field", "image_field", "image_search_field", "gender_field", "audio_field")
    used = [profile.get(key) or "" for key in keys]
    return [name for name in dict.fromkeys(used) if name and name not in field_names]


def field_conflict(profile: dict) -> Optional[str]:
    """Explain why a profile's fetched values would overwrite something, if they would."""
    taken = {profile["word_field"]: "Word field"}
    if profile.get("image_search_field"):
        taken[profile["image_search_field"]] = "Image search field"
    for key, label in (
        ("frequency_field", "Frequency field"),
        ("image_field", "Image field"),
        ("gender_field", "Gender field"),
        ("audio_field", "Pronunciation field"),
    ):
        name = profile.get(key)
        if not name:
            continue
        if name in taken:
            return f'{label} and {taken[name]} are both set to "{name}". Choose a different field for one of them.'
        taken[name] = label
    return None


@dataclass
class FetchResult:
    word: str = ""
    image_query: str = ""
    skipped_no_word: bool = False
    frequency_set: bool = False
    frequency_skipped_existing: bool = False
    frequency_not_found: bool = False
    image_set: bool = False
    image_skipped_existing: bool = False
    image_not_found: bool = False
    image_error: Optional[str] = None
    gender_set: bool = False
    gender_skipped_existing: bool = False
    gender_not_found: bool = False
    gender_error: Optional[str] = None
    gender_cleared: bool = False
    audio_set: bool = False
    audio_skipped_existing: bool = False
    audio_not_found: bool = False
    audio_error: Optional[str] = None
    audio_rejected: bool = False
    missing_fields: List[str] = field(default_factory=list)


def fetch_for_note(
    col,
    note: Note,
    profile: dict,
    pexels_api_key: str,
    pixabay_api_key: str,
    overwrite: bool = False,
    forvo_api_key: Optional[str] = "",
) -> FetchResult:
    """Fill the note's fields in memory; the caller saves the note.

    Pass forvo_api_key=None to leave pronunciations out of this fetch.
    """
    result = FetchResult()

    result.missing_fields = missing_fields(profile, note.keys())
    if result.missing_fields:
        return result

    word = plain_text(note[profile["word_field"]])
    result.word = word
    if not word:
        result.skipped_no_word = True
        return result

    freq_field = profile["frequency_field"]
    if not is_blank(note[freq_field]) and not overwrite:
        result.frequency_skipped_existing = True
    else:
        freq_value = frequency.lookup(word, profile["frequency_list_path"])
        if freq_value is not None:
            note[freq_field] = freq_value
            result.frequency_set = True
        else:
            result.frequency_not_found = True

    image_field = profile["image_field"]
    if not is_blank(note[image_field]) and not overwrite:
        result.image_skipped_existing = True
    else:
        image_search_field = profile.get("image_search_field") or ""
        image_query = word
        if image_search_field:
            image_query = plain_text(note[image_search_field]) or word
        result.image_query = image_query

        image_bytes, error = images.search_and_download(image_query, pexels_api_key, pixabay_api_key)
        if image_bytes:
            filename = images.save_to_media(col, image_query, image_bytes)
            note[image_field] = f'<img src="{filename}">'
            result.image_set = True
        else:
            result.image_not_found = True
            result.image_error = error

    gender_field = profile.get("gender_field") or ""
    if gender_field:
        if not is_blank(note[gender_field]) and not overwrite:
            result.gender_skipped_existing = True
        else:
            language_code = profile.get("gender_language") or gender.DEFAULT_LANGUAGE
            gender_value, gender_err, answered = gender.lookup(word, language_code)
            if gender_value:
                note[gender_field] = gender_value
                result.gender_set = True
            else:
                if answered and note[gender_field] != "":
                    note[gender_field] = ""
                    result.gender_cleared = True
                result.gender_not_found = True
                result.gender_error = gender_err

    audio_field = profile.get("audio_field") or ""
    if audio_field and forvo_api_key is not None:
        if not is_blank(note[audio_field]) and not overwrite:
            result.audio_skipped_existing = True
        else:
            pronunciation = forvo.search_and_download(word, profile.get("audio_language") or "", forvo_api_key)
            if pronunciation.audio:
                filename = forvo.save_to_media(col, word, pronunciation)
                note[audio_field] = f"[sound:{filename}]"
                result.audio_set = True
            else:
                result.audio_not_found = True
                result.audio_error = pronunciation.error
                result.audio_rejected = pronunciation.rejected

    return result
