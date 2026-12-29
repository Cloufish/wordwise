"""The daily automatic fill. Free of GUI code, so that it can be tested.

It runs while the user reviews or edits, so it works in three parts: prepare() reads
the notes, fetch() takes as long as the websites need but doesn't change the
collection, and save() quickly writes everything at once.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Callable, Dict, List, Tuple

from anki.collection import OpChanges
from anki.errors import NotFoundError
from anki.notes import Note

from . import bulk, card_order, net, profiles, scan, storage
from .fetcher import TARGETS
from .misses import Misses
from .text import is_blank

# Keeps a large backlog from sending thousands of requests in one go.
MAX_NOTES = 500
# Without internet every lookup fails, so stop after this many notes in a row.
_MAX_UNREACHABLE = 3

_FILE = "daily_fill.json"


def is_due(anki_profile: str, today: date) -> bool:
    return storage.read(_FILE, {}).get(anki_profile) != today.isoformat()


def mark_done(anki_profile: str, day: date) -> None:
    storage.write(_FILE, {**storage.read(_FILE, {}), anki_profile: day.isoformat()})


@dataclass
class Prepared:
    # Each note with its Wordwise profile.
    notes: List[Tuple[Note, dict]] = field(default_factory=list)
    problems: List[str] = field(default_factory=list)


@dataclass
class Fetched:
    note_id: int
    # The fields that the values were looked up with, as they were then.
    sources: Dict[str, str]
    values: Dict[str, str]


@dataclass
class Outcome:
    summary: bulk.BulkSummary = field(default_factory=bulk.BulkSummary)
    offline: bool = False


@dataclass
class Saved:
    count: int = 0
    changes: OpChanges = field(default_factory=OpChanges)


def prepare(col, cfg: dict, misses: Misses) -> Prepared:
    found = scan.find_incomplete_notes(col, cfg, misses)
    finder = profiles.ProfileFinder(col, cfg["profiles"])
    # Newest first, so that today's cards don't have to wait for a large backlog.
    notes = [col.get_note(note_id) for note_id in sorted(found.note_ids, reverse=True)[:MAX_NOTES]]
    return Prepared([(note, finder.for_note(note)) for note in notes], found.problems)


def fetch(
    col,
    notes: List[Tuple[Note, dict]],
    cfg: dict,
    misses: Misses,
    fetched: List[Fetched],
    want_cancel: Callable[[], bool],
) -> Outcome:
    """Adds what it finds to `fetched`, which can be saved even before this is done.

    Of the collection, only the media folder is used."""
    changed: List[Note] = []
    run = bulk.Run(col, cfg, False, misses, changed.append)
    outcome = Outcome(run.summary)
    unreachable = 0
    for note, profile in notes:
        if want_cancel():
            break
        before = dict(note.items())
        result = run.fetch(note, profile, TARGETS, postpone_images=True)
        if changed:
            changed.clear()
            values = {name: value for name, value in note.items() if value and value != before[name]}
            names = [profile["word_field"], profile.get("sentence_field")]
            fetched.append(Fetched(note.id, {name: before[name] for name in names if name}, values))

        if result.fetched_online:
            unreachable = 0
        elif any(map(net.is_network_error, result.errors)):
            unreachable += 1
        if unreachable == _MAX_UNREACHABLE:
            outcome.offline = True
            break
    return outcome


def save(col, fetched: List[Fetched]) -> Saved:
    """Fill what is still blank, as one undo step. Changes made meanwhile are kept."""
    saved = Saved()
    undo = bulk.UndoStep(col)
    for item in fetched:
        try:
            note = col.get_note(item.note_id)
        except NotFoundError:
            continue
        if any(name not in note or note[name] != value for name, value in item.sources.items()):
            continue
        values = {name: value for name, value in item.values.items() if name in note and is_blank(note[name])}
        if values:
            for name, value in values.items():
                note[name] = value
            saved.changes = undo.save(note)
            saved.count += 1
    return saved


def message(count: int, outcome: Outcome, problems: List[str]) -> str:
    """What to tell the user; empty if there is nothing to say."""
    lines = []
    if count:
        lines.append(f"Wordwise filled {count} note{'' if count == 1 else 's'}.")
    if outcome.summary.images_stopped:
        lines.append(f"Wordwise stopped fetching images: {outcome.summary.last_image_error}")
    if outcome.summary.dictionary_stopped:
        lines.append(f"Wordwise stopped asking the dictionary: {outcome.summary.last_dictionary_error}.")
    if outcome.summary.audio_stopped:
        lines.append(f"Wordwise stopped fetching pronunciations: {outcome.summary.last_audio_error}")
    if outcome.summary.translation_stopped:
        lines.append(f"Wordwise stopped translating sentences: {outcome.summary.last_translation_error}")
    if problems:
        lines.append("Fix in Tools ▸ Wordwise Settings…: " + "; ".join(problems))
    return "\n".join(lines)


def sorted_message(plan: card_order.Plan) -> str:
    text = "Wordwise sorted your new cards by frequency."
    if plan.example:
        word, number, rank = plan.example
        text += (
            f'\nCards with another number than your frequency list: {plan.differing}, e.g. "{word}" has {number} '
            f"instead of {rank}. Tools ▸ Wordwise: Sort New Cards by Frequency… explains how to replace them."
        )
    return text
