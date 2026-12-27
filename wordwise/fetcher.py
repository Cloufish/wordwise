"""Core fetch logic shared by the browser bulk action and the editor button."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Collection, List, Optional

from anki.notes import Note
from anki.utils import strip_html

from . import forvo, frequency, gender, images
from .misses import Misses

# What can be fetched. The target field of each is in the profile as "<name>_field".
FREQUENCY, IMAGE, GENDER, AUDIO = TARGETS = ("frequency", "image", "gender", "audio")

# What Anki's editor can leave behind in a field that looks empty.
_INVISIBLE = re.compile(r"</?(?:br|div|p|span)\b[^>]*>|&nbsp;|\s", re.IGNORECASE)

_LINE_BREAK = re.compile(
    r"</?(?:br|div|p|[uod]l|li|dt|dd|table|tr|td|th|h[1-6]|hr|blockquote)\b[^>]*>", re.IGNORECASE
)

# Parts of a dictionary entry: "1." or "[1]" (but not "1.5"), a bullet, "(countable)".
_FIRST_ITEM = re.compile(r"[(\[]?1[.)\]](?!\d)")
_ITEM_MARKER = re.compile(r"^(?:[(\[]?\d{1,2}[.)\]](?!\d)|[•·*–-])\s*")
_LABELS = re.compile(r"^(?:(?:\([^()]*\)|\[[^\[\]]*\])\s*)+")
_PARTS_OF_SPEECH = {
    "noun", "proper noun", "pronoun", "verb", "adjective", "adverb", "preposition", "conjunction", "interjection",
    "determiner", "article", "numeral", "particle", "phrase", "n", "v", "adj", "adv", "prep", "conj",
}  # fmt: skip


def is_blank(value: str) -> bool:
    return not _INVISIBLE.sub("", value)


def _lines(value: str) -> List[str]:
    """The visible lines of a field, without formatting."""
    text = strip_html(_LINE_BREAK.sub("\n", value))
    return [" ".join(line.split()) for line in text.splitlines() if line.strip()]


def plain_text(value: str) -> str:
    """Field content without formatting: "<b>Haus</b>&nbsp;" -> "Haus"."""
    return " ".join(_lines(value))


def first_meaning(definition: str) -> str:
    """The first meaning in a dictionary entry: "Noun<br>1. (countable) house; home" -> "house"."""
    lines = _lines(definition)
    # Headings, grammar and pronunciation can come before a numbered list of meanings.
    start = next((i for i, line in enumerate(lines) if _FIRST_ITEM.match(line)), 0)
    lines = lines[start:]
    for i, line in enumerate(lines):
        is_heading = line.lower().rstrip(".:") in _PARTS_OF_SPEECH and i + 1 < len(lines)
        meaning = _LABELS.sub("", _ITEM_MARKER.sub("", line)).split(";")[0].strip()
        if meaning and not is_heading:
            return meaning
    return ""


def image_query(note, profile: dict) -> str:
    """What to search images for: the first meaning in the search field, or else the word."""
    search_field = profile.get("image_search_field")
    meaning = first_meaning(note[search_field]) if search_field else ""
    return meaning or plain_text(note[profile["word_field"]])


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
    skipped_no_word: bool = False
    frequency_set: bool = False
    frequency_not_found: bool = False
    image_set: bool = False
    image_not_found: bool = False
    image_error: Optional[str] = None
    image_postponed: bool = False
    image_refused_by: List[str] = field(default_factory=list)
    gender_set: bool = False
    gender_not_found: bool = False
    gender_error: Optional[str] = None
    gender_cleared: bool = False
    audio_set: bool = False
    audio_not_found: bool = False
    audio_error: Optional[str] = None
    audio_rejected: bool = False
    missing_fields: List[str] = field(default_factory=list)


def miss_key(target: str, profile: dict, cfg: dict, word: str, query: str) -> Optional[str]:
    """Names an online lookup, so that one without a result can be remembered."""
    if target == IMAGE:
        providers = "+".join(name for name in ("pexels", "pixabay") if cfg[f"{name}_api_key"])
        return f"image:{providers}:{query}"
    if target == GENDER:
        return f"gender:{profile.get('gender_language') or gender.DEFAULT_LANGUAGE}:{word}"
    if target == AUDIO:
        return f"audio:{profile.get('audio_language') or ''}:{word}"
    return None


def fetch_for_note(
    col,
    note: Note,
    profile: dict,
    cfg: dict,
    misses: Misses,
    overwrite: bool = False,
    targets: Collection[str] = TARGETS,
    postpone_images: bool = False,
) -> FetchResult:
    """Look up the given targets and fill the note's fields in memory; the caller saves the note.

    With postpone_images, an image that Pexels' hourly limit doesn't allow yet is left
    for later. Otherwise Pixabay is asked instead, which is only fine for single notes.
    """
    result = FetchResult()

    result.missing_fields = missing_fields(profile, note.keys())
    if result.missing_fields:
        return result

    word = plain_text(note[profile["word_field"]])
    if not word:
        result.skipped_no_word = True
        return result

    query = image_query(note, profile)
    keys = {target: miss_key(target, profile, cfg, word, query) for target in TARGETS}

    def is_due(target: str) -> bool:
        name = profile.get(f"{target}_field")
        if target not in targets or not name:
            return False
        return (overwrite or is_blank(note[name])) and not misses.is_known(keys[target])

    if is_due(FREQUENCY):
        rank = frequency.lookup(word, profile["frequency_list_path"])
        if rank is not None:
            note[profile["frequency_field"]] = rank
            result.frequency_set = True
        else:
            result.frequency_not_found = True

    if is_due(IMAGE) and postpone_images and cfg["pexels_api_key"] and images.pexels_wait() > 0:
        result.image_postponed = True
    elif is_due(IMAGE):
        image = images.search_and_download(query, cfg["pexels_api_key"], cfg["pixabay_api_key"])
        result.image_error = image.error
        result.image_refused_by = image.refused_by
        if image.data:
            filename = images.save_to_media(col, query, image.data)
            note[profile["image_field"]] = f'<img src="{filename}">'
            result.image_set = True
            misses.forget(keys[IMAGE])
        else:
            result.image_not_found = True
            if image.not_found:
                misses.add(keys[IMAGE])

    if is_due(GENDER):
        gender_field = profile["gender_field"]
        value, error, answered = gender.lookup(word, profile.get("gender_language") or gender.DEFAULT_LANGUAGE)
        if value:
            note[gender_field] = value
            result.gender_set = True
            misses.forget(keys[GENDER])
        else:
            result.gender_not_found = True
            result.gender_error = error
            if answered:
                misses.add(keys[GENDER])
                if note[gender_field] != "":
                    note[gender_field] = ""
                    result.gender_cleared = True

    if is_due(AUDIO):
        pronunciation = forvo.search_and_download(word, profile.get("audio_language") or "", cfg["forvo_api_key"])
        if pronunciation.audio:
            filename = forvo.save_to_media(col, word, pronunciation)
            note[profile["audio_field"]] = f"[sound:{filename}]"
            result.audio_set = True
            misses.forget(keys[AUDIO])
        else:
            result.audio_not_found = True
            result.audio_error = pronunciation.error
            result.audio_rejected = pronunciation.rejected
            if pronunciation.not_found:
                misses.add(keys[AUDIO])

    return result
