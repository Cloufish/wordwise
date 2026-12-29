"""Core fetch logic shared by the browser bulk action and the editor button."""

from __future__ import annotations

import html
from dataclasses import dataclass, field
from typing import Collection, Dict, FrozenSet, List, NamedTuple, Optional

from anki.notes import Note

from . import dictionary, forms, forvo, frequency, images, languages, text, translate
from .misses import Misses

# What can be fetched. The target field of each is in the profile as "<name>_field".
TARGETS = ("frequency", "image", "gender", "audio", "ipa", "forms", "translation")
FREQUENCY, IMAGE, GENDER, AUDIO, IPA, FORMS, TRANSLATION = TARGETS
FROM_DICTIONARY = (GENDER, IPA, FORMS)

# Irregular forms are spread over up to three fields.
_FORMS_KEYS = ("forms_field_1", "forms_field_2", "forms_field_3")


def target_fields(profile: dict, target: str) -> List[str]:
    """The fields a target is written to; empty if the profile doesn't use it."""
    keys = _FORMS_KEYS if target == FORMS else (f"{target}_field",)
    return [profile[key] for key in keys if profile.get(key)]


def is_unfilled(values, fields: List[str]) -> bool:
    """`values` is a note, or its field values by name."""
    return bool(fields) and all(text.is_blank(values[name]) for name in fields)


class Source(NamedTuple):
    """What a note offers to look things up with."""

    word: str
    # The word as dictionaries list it, without an article.
    headword: str
    language: str
    image_query: str
    sentence: str
    # What the definition says about the word, if anything.
    word_types: FrozenSet[str]
    meaning: str


def read_source(values, profile: dict) -> Source:
    word = text.plain_text(values[profile["word_field"]])
    definition = values[profile["image_search_field"]] if profile.get("image_search_field") else ""
    meaning = text.first_meaning(definition)
    language = _language(profile)
    return Source(
        word=word,
        headword=text.headword(word, language),
        language=language,
        image_query=meaning or word,
        sentence=text.sentence(values[profile["sentence_field"]]) if profile.get("sentence_field") else "",
        word_types=frozenset(text.word_types(definition)),
        meaning=meaning,
    )


def _language(profile: dict) -> str:
    return profile.get("gender_language") or dictionary.DEFAULT_LANGUAGE


def can_look_up(target: str, source: Source) -> bool:
    if target == TRANSLATION:
        return bool(source.sentence)
    if target == GENDER and not languages.get(source.language).has_gender:
        return False
    if target == GENDER and source.word_types and "noun" not in source.word_types:
        return False
    if target == FORMS and not languages.get(source.language).has_forms:
        return False
    return bool(source.word)


def missing_fields(profile: dict, field_names) -> List[str]:
    """Fields the profile uses that the note type lacks (e.g. since renamed)."""
    used = [profile.get(key) or "" for key in ("word_field", "image_search_field", "sentence_field")]
    for target in TARGETS:
        used += target_fields(profile, target)
    return [name for name in dict.fromkeys(used) if name and name not in field_names]


def field_conflict(profile: dict) -> Optional[str]:
    """Explain why a profile's fetched values would overwrite something, if they would."""
    taken = {profile["word_field"]: "Word field"}
    for key, label in (("image_search_field", "Definition field"), ("sentence_field", "Sentence field")):
        if profile.get(key):
            taken[profile[key]] = label
    for key, label in (
        ("frequency_field", "Frequency field"),
        ("image_field", "Image field"),
        ("gender_field", "Gender field"),
        ("audio_field", "Pronunciation field"),
        ("ipa_field", "IPA field"),
        ("forms_field_1", "Irregular forms field 1"),
        ("forms_field_2", "Irregular forms field 2"),
        ("forms_field_3", "Irregular forms field 3"),
        ("translation_field", "Translation field"),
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
    dictionary_refused: bool = False
    ipa_set: bool = False
    ipa_not_found: bool = False
    ipa_error: Optional[str] = None
    forms_set: bool = False
    forms_not_found: bool = False
    forms_error: Optional[str] = None
    # The word has no irregular forms, which is not an error.
    forms_regular: bool = False
    translation_set: bool = False
    translation_error: Optional[str] = None
    translation_refused: bool = False
    missing_fields: List[str] = field(default_factory=list)

    @property
    def fetched_online(self) -> bool:
        return (
            self.image_set
            or self.gender_set
            or self.audio_set
            or self.ipa_set
            or self.forms_set
            or self.translation_set
        )

    @property
    def changed(self) -> bool:
        return self.frequency_set or self.gender_cleared or self.fetched_online

    @property
    def errors(self) -> List[str]:
        """Why lookups failed; gender, IPA and forms often share a reason."""
        reasons = (
            self.image_error,
            self.gender_error,
            self.ipa_error,
            self.forms_error,
            self.audio_error,
            self.translation_error,
        )
        return [reason for reason in dict.fromkeys(reasons) if reason]


def miss_key(target: str, profile: dict, cfg: dict, source: Source) -> Optional[str]:
    """Names an online lookup, so that one without a result can be remembered."""
    if target == IMAGE:
        providers = "+".join(name for name in ("pexels", "pixabay") if cfg[f"{name}_api_key"])
        # A word is searched in its own language, a meaning in English.
        language = "" if source.meaning else f"{source.language}:"
        return f"image:{providers}:{language}{source.image_query}"
    if target in FROM_DICTIONARY:
        # The definition decides between entries, so another definition is another lookup.
        parts = [target, _language(profile), source.headword, *sorted(source.word_types), source.meaning]
        return ":".join(part for part in parts if part)
    if target == AUDIO:
        return f"audio:{profile.get('audio_language') or ''}:{source.headword}"
    return None


def frequency_rank(profile: dict, source: Source) -> Optional[str]:
    path = profile["frequency_list_path"]
    return frequency.lookup(source.word, path) or frequency.lookup(source.headword, path)


def _spread(values: List[str], fields: List[str]) -> Dict[str, str]:
    """One value per field. If there are more values than fields, the last field gets the rest."""
    last = len(fields) - 1
    if len(values) > len(fields):
        values = [*values[:last], ", ".join(values[last:])]
    return {name: values[i] if i < len(values) else "" for i, name in enumerate(fields)}


def _html(value: str) -> str:
    return html.escape(value, quote=False)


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

    source = read_source(note, profile)
    if not source.word and not (source.sentence and target_fields(profile, TRANSLATION)):
        result.skipped_no_word = True
        return result

    query = source.image_query
    keys = {target: miss_key(target, profile, cfg, source) for target in TARGETS}

    def is_due(target: str) -> bool:
        fields = target_fields(profile, target)
        if target not in targets or not fields or not can_look_up(target, source):
            return False
        return (overwrite or is_unfilled(note, fields)) and not misses.is_known(keys[target])

    if is_due(FREQUENCY):
        rank = frequency_rank(profile, source)
        if rank is not None:
            note[profile["frequency_field"]] = rank
            result.frequency_set = True
        else:
            result.frequency_not_found = True

    if is_due(IMAGE) and postpone_images and cfg["pexels_api_key"] and images.pexels_wait() > 0:
        result.image_postponed = True
    elif is_due(IMAGE):
        language = "" if source.meaning else source.language
        image = images.search_and_download(query, cfg["pexels_api_key"], cfg["pixabay_api_key"], language)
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

    from_dictionary = [target for target in FROM_DICTIONARY if is_due(target)]
    if from_dictionary:
        reply = dictionary.look_up(source.headword, source.language)
        result.dictionary_refused = reply.refused

    if GENDER in from_dictionary:
        gender_field = profile["gender_field"]
        value, error = dictionary.gender(reply, source.word_types, source.meaning)
        if value:
            note[gender_field] = value
            result.gender_set = True
            misses.forget(keys[GENDER])
        else:
            result.gender_not_found = True
            result.gender_error = error
            if reply.answered:
                if reply.entries and not dictionary.is_noun(reply, source.word_types, source.meaning):
                    misses.settle(keys[GENDER])
                else:
                    misses.add(keys[GENDER])
                if note[gender_field] != "":
                    note[gender_field] = ""
                    result.gender_cleared = True

    if IPA in from_dictionary:
        value, error = dictionary.ipa(reply, source.word_types, source.meaning)
        reading = dictionary.reading(reply, source.word_types, source.meaning)
        if reading in source.word:
            reading = ""
        if value or reading:
            note[profile["ipa_field"]] = _html(" ".join(part for part in (reading, value) if part))
            result.ipa_set = True
            misses.forget(keys[IPA])
        else:
            result.ipa_not_found = True
            result.ipa_error = error
            if reply.answered:
                misses.add(keys[IPA])

    if FORMS in from_dictionary:
        found = forms.find(reply, source.word_types, source.meaning)
        if found.forms:
            for name, value in _spread(found.forms, target_fields(profile, FORMS)).items():
                note[name] = _html(value)
            result.forms_set = True
            misses.forget(keys[FORMS])
        else:
            result.forms_not_found = True
            result.forms_regular = found.is_regular
            if found.is_regular:
                misses.settle(keys[FORMS])
            else:
                result.forms_error = found.error
                if reply.answered:
                    misses.add(keys[FORMS])

    if is_due(AUDIO):
        pronunciation = forvo.search_and_download(
            source.headword, profile.get("audio_language") or "", cfg["forvo_api_key"]
        )
        if pronunciation.audio:
            filename = forvo.save_to_media(col, source.word, pronunciation)
            note[profile["audio_field"]] = f"[sound:{filename}]"
            result.audio_set = True
            misses.forget(keys[AUDIO])
        else:
            result.audio_not_found = True
            result.audio_error = pronunciation.error
            result.audio_rejected = pronunciation.rejected
            if pronunciation.not_found:
                misses.add(keys[AUDIO])

    if is_due(TRANSLATION):
        translation = translate.translate(
            source.sentence, source.language, profile.get("translation_language") or "", cfg["deepl_api_key"]
        )
        result.translation_error = translation.error
        result.translation_refused = translation.refused
        if translation.text:
            note[profile["translation_field"]] = _html(translation.text)
            result.translation_set = True

    return result
