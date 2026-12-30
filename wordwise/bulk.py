"""Fetching for many notes at once. Free of GUI code, so that it can be tested."""

from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from typing import Callable, Collection, List

from anki.collection import OpChanges
from anki.notes import Note

from . import fetcher, images, profiles, text
from .fetcher import AUDIO, FROM_DICTIONARY, IMAGE, TARGETS, TRANSLATION
from .misses import Misses


@dataclass
class BulkSummary:
    notes_touched: int = 0
    updated_frequency: int = 0
    updated_image: int = 0
    not_found_frequency: int = 0
    not_found_image: int = 0
    skipped_no_word: int = 0
    skipped_no_profile: int = 0
    skipped_missing_fields: int = 0
    last_missing_field: str = ""
    last_image_error: str = ""
    # The site that is asked for every image, and so sets the limit.
    image_site: str = ""
    # Images not fetched because the run was cancelled while waiting for that site's limit.
    images_left: int = 0
    images_stopped: bool = False
    updated_gender: int = 0
    not_found_gender: int = 0
    updated_ipa: int = 0
    not_found_ipa: int = 0
    updated_forms: int = 0
    not_found_forms: int = 0
    # The last problem with gender, IPA or irregular forms.
    last_dictionary_error: str = ""
    dictionary_stopped: bool = False
    updated_audio: int = 0
    not_found_audio: int = 0
    last_audio_error: str = ""
    audio_stopped: bool = False
    updated_translation: int = 0
    last_translation_error: str = ""
    translation_stopped: bool = False
    cancelled: bool = False
    notes_processed: int = 0
    problems: List[str] = field(default_factory=list)


def format_duration(seconds: float) -> str:
    hours, minutes = divmod(max(1, math.ceil(seconds / 60)), 60)
    return " ".join(part for part in (f"{hours} h" if hours else "", f"{minutes} min" if minutes else "") if part)


class UndoStep:
    """Saves notes so that a single undo reverts them all. Anki only keeps 30 steps."""

    def __init__(self, col):
        self._col = col
        self._step = None
        self._last_seen = None

    def save(self, note: Note) -> OpChanges:
        """Returns the changes of the whole step so far."""
        # Merging includes everything since our step. If something else changed the
        # collection in between (VocabSieve can add notes during a run), start a new
        # step, or undoing ours would revert that change as well.
        if self._step is None or self._col.undo_status().last_step != self._last_seen:
            self._step = self._col.add_custom_undo_entry("Wordwise")
        self._col.update_note(note)
        changes = self._col.merge_undo_entries(self._step)
        self._last_seen = self._col.undo_status().last_step
        return changes


class Run:
    """Fetches for one note at a time, passes it to `save` if it changed, and keeps the summary."""

    def __init__(self, col, cfg: dict, overwrite: bool, misses: Misses, save: Callable[[Note], object]):
        self.summary = BulkSummary(image_site=images.first_site(cfg).capitalize())
        self._col = col
        self._cfg = cfg
        self._overwrite = overwrite
        self._misses = misses
        self._save = save
        self._touched = set()
        # (profile, target) that Forvo or DeepL refused (e.g. limit reached): stop asking.
        self._refused = set()
        self._image_refused = False

    def fetch(self, note: Note, profile: dict, targets: Collection[str], postpone_images: bool = False) -> fetcher.FetchResult:
        stopped = {IMAGE} if self.summary.images_stopped else set()
        if self.summary.dictionary_stopped:
            stopped.update(FROM_DICTIONARY)
        stopped |= {target for target in (AUDIO, TRANSLATION) if (id(profile), target) in self._refused}
        result = fetcher.fetch_for_note(
            self._col,
            note,
            profile,
            self._cfg,
            self._misses,
            self._overwrite,
            [target for target in targets if target not in stopped],
            postpone_images,
        )
        if result.changed:
            self._save(note)
            self._touched.add(note.id)
        self._record(result, note, profile)
        return result

    def _record(self, result: fetcher.FetchResult, note: Note, profile: dict) -> None:
        summary = self.summary
        summary.notes_touched = len(self._touched)
        if result.missing_fields:
            summary.skipped_missing_fields += 1
            problem = f'Note type "{note.note_type()["name"]}" has no field "{result.missing_fields[0]}"'
            summary.last_missing_field = profiles.about(profile, problem)
        summary.skipped_no_word += result.skipped_no_word
        summary.updated_frequency += result.frequency_set
        summary.not_found_frequency += result.frequency_not_found

        summary.updated_image += result.image_set
        summary.not_found_image += result.image_not_found
        if result.image_refused_by or (result.image_not_found and not self._image_refused):
            summary.last_image_error = result.image_error or summary.last_image_error
        if result.image_refused_by:
            self._image_refused = True
            if images.first_site(self._cfg) in result.image_refused_by:
                # Pixabay is no substitute for a whole run: it doesn't want mass queries.
                summary.images_stopped = True
            else:
                self._cfg = {**self._cfg, "pixabay_api_key": ""}

        summary.updated_gender += result.gender_set
        summary.not_found_gender += result.gender_not_found
        summary.updated_ipa += result.ipa_set
        summary.not_found_ipa += result.ipa_not_found
        summary.updated_forms += result.forms_set
        summary.not_found_forms += result.forms_not_found
        summary.last_dictionary_error = (
            result.gender_error or result.ipa_error or result.forms_error or summary.last_dictionary_error
        )
        summary.dictionary_stopped = summary.dictionary_stopped or result.dictionary_refused

        summary.updated_audio += result.audio_set
        summary.not_found_audio += result.audio_not_found
        if not summary.audio_stopped:
            summary.last_audio_error = result.audio_error or summary.last_audio_error
        if result.audio_rejected:
            self._refused.add((id(profile), AUDIO))
            summary.audio_stopped = True

        summary.updated_translation += result.translation_set
        if not summary.translation_stopped:
            summary.last_translation_error = result.translation_error or summary.last_translation_error
        if result.translation_refused:
            self._refused.add((id(profile), TRANSLATION))
            summary.translation_stopped = True


def run(
    col,
    note_ids: List[int],
    cfg: dict,
    overwrite: bool,
    misses: Misses,
    update_progress: Callable[[str, int, int], None],
    want_cancel: Callable[[], bool],
) -> BulkSummary:
    """Fetch for each note. Images that have to wait for the hourly limit come last, so
    that they don't hold up everything else."""
    run = Run(col, cfg, overwrite, misses, UndoStep(col).save)
    summary = run.summary
    finder = profiles.ProfileFinder(col, cfg["profiles"])
    summary.problems = finder.problems

    def label(progress: str, note: Note, profile: dict) -> str:
        word = text.plain_text(note[profile["word_field"]]) if profile["word_field"] in note else ""
        return f"Wordwise: {progress}" + (f" — {word}" if word else "")

    postponed = []
    total = len(note_ids)
    for i, note_id in enumerate(note_ids, start=1):
        if want_cancel():
            summary.cancelled = True
            break
        note = col.get_note(note_id)
        profile = finder.for_note(note)
        summary.notes_processed += 1
        if profile is None:
            summary.skipped_no_profile += 1
            continue
        update_progress(label(f"note {i}/{total}", note, profile), i, total)
        if run.fetch(note, profile, TARGETS, postpone_images=True).image_postponed:
            postponed.append((note_id, profile))

    def wait_for_limit() -> bool:
        """Returns False if cancelled."""
        while not want_cancel():
            seconds = images.wait(cfg)
            if seconds <= 0:
                return True
            update_progress(
                f"Wordwise: waiting for the hourly limit of {summary.image_site}, about {format_duration(seconds)}\n"
                f"{summary.images_left} images left, everything else is done. You can cancel and continue later.",
                len(postponed) - summary.images_left,
                len(postponed),
            )
            time.sleep(min(seconds, 0.5))
        return False

    summary.images_left = len(postponed)
    for i, (note_id, profile) in enumerate(postponed, start=1):
        if summary.cancelled or summary.images_stopped or not wait_for_limit():
            break
        note = col.get_note(note_id)
        update_progress(label(f"image {i}/{len(postponed)}", note, profile), i, len(postponed))
        run.fetch(note, profile, [IMAGE])
        summary.images_left -= 1
    return summary
