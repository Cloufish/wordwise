"""Sorts new cards by the rank in their frequency field, so the most common words come first."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, NamedTuple, Optional, Set, Tuple

from . import fetcher, profiles, text

UNDO_NAME = "Wordwise: Sort New Cards"

# The first number, which can have thousands separators: "1,500", "1 500" or "150/5000".
_NUMBER = re.compile(r"\d{1,3}(?:[ .,'’]\d{3})+(?!\d)|\d+")

# Deck options, by the numbers Anki saves for them.
_GATHER_BY_DECK, _GATHER_BY_POSITION = 0, 1
_SORT_BY_CARD_TYPE, _SORT_AS_GATHERED = 0, 1


class _Note(NamedTuple):
    # None if the field has no number.
    frequency: Optional[int]
    # Where the note is now.
    position: int
    note_id: int
    card_ids: List[int]
    is_together: bool


@dataclass
class Plan:
    # Card IDs in their new order, for each frequency list that isn't in order yet.
    queues: List[List[int]] = field(default_factory=list)
    card_count: int = 0
    without_frequency: int = 0
    # Cards with another number than the frequency list has, and one of them: word, number, rank.
    differing: int = 0
    example: Optional[Tuple[str, int, int]] = None
    # Names of deck options with which Anki shows new cards in another order.
    other_order: List[str] = field(default_factory=list)
    # Profiles that could not be used, and why.
    problems: List[str] = field(default_factory=list)


def read_number(value: str) -> Optional[int]:
    found = _NUMBER.search(text.plain_text(value))
    return int(re.sub(r"\D", "", found.group())) if found else None


def plan(col, cfg: dict) -> Plan:
    result = Plan()
    finder = profiles.ProfileFinder(col, cfg["profiles"])
    result.problems.extend(finder.problems)
    # Ranks from different lists can't be compared, so each list gets its own order.
    notes_by_list: Dict[str, List[_Note]] = {}
    # Deck limit of the profile (or None) -> decks with new cards
    decks_by_scope: Dict[Optional[int], Set[int]] = {}

    for note_type_name in dict.fromkeys(profile["note_type"] for profile in cfg["profiles"]):
        notetype = col.models.by_name(note_type_name)
        if notetype is None:
            result.problems.append(f'Note type "{note_type_name}" no longer exists')
            continue
        names = col.models.field_names(notetype)
        decks = profiles.home_decks_by_note(col, notetype["id"])

        for note_id, cards in _new_cards(col, notetype["id"]).items():
            profile = finder.find(note_type_name, decks[note_id])
            if profile is None or not profile.get("frequency_field"):
                continue
            missing = fetcher.missing_fields(profile, names)
            for name in missing:
                problem = profiles.about(profile, f'Note type "{note_type_name}" has no field "{name}"')
                if problem not in result.problems:
                    result.problems.append(problem)
            if missing:
                continue

            joined = col.db.scalar("select flds from notes where id = ?", note_id)
            values = dict(zip(names, joined.split("\x1f")))
            frequency = read_number(values[profile["frequency_field"]])
            positions = [position for _, _, position in cards]
            notes_by_list.setdefault(profile["frequency_list_path"], []).append(
                _Note(frequency, min(positions), note_id, [card[0] for card in cards], len(set(positions)) == 1)
            )
            decks_by_scope.setdefault(profile.get("deck_id") or None, set()).update(card[1] for card in cards)

            result.card_count += len(cards)
            if frequency is None:
                result.without_frequency += len(cards)
                continue
            source = fetcher.read_source(values, profile)
            rank = fetcher.frequency_rank(profile, source)
            if rank is not None and int(rank) != frequency:
                result.differing += len(cards)
                result.example = result.example or (source.word, frequency, int(rank))

    for notes in notes_by_list.values():
        notes.sort(key=lambda note: (note.frequency is None, note.frequency or 0, note.position, note.note_id))
        if not _is_in_order(notes):
            result.queues.append([card_id for note in notes for card_id in note.card_ids])
    result.other_order = _options_with_another_order(col, decks_by_scope)
    return result


def apply(col, planned: Plan):
    """Renumber the cards as a single undo step."""
    undo = col.add_custom_undo_entry(UNDO_NAME)
    for card_ids in planned.queues:
        col.sched.reposition_new_cards(
            card_ids, starting_from=0, step_size=1, randomize=False, shift_existing=False
        )
    return col.merge_undo_entries(undo)


def _new_cards(col, notetype_id: int) -> Dict[int, List[Tuple[int, int, int]]]:
    """Note ID -> (card ID, deck ID, position) of its new cards.

    Cards in a filtered deck are left out, because they have a different order there.
    """
    rows = col.db.all(
        "select nid, id, did, due from cards where type = 0 and odid = 0 "
        "and nid in (select id from notes where mid = ?) order by nid, ord",
        notetype_id,
    )
    result: Dict[int, List[Tuple[int, int, int]]] = {}
    for note_id, card_id, deck_id, position in rows:
        result.setdefault(note_id, []).append((card_id, deck_id, position))
    return result


def _is_in_order(notes: List[_Note]) -> bool:
    return all(note.is_together for note in notes) and all(
        a.position < b.position for a, b in zip(notes, notes[1:])
    )


def _options_with_another_order(col, decks_by_scope: Dict[Optional[int], Iterable[int]]) -> List[str]:
    """Anki uses the options of the deck you click for all of its sub-decks, so check parents too."""
    # Deck you could click -> decks in it with new cards
    clickable: Dict[int, Set[int]] = {}
    for scope, deck_ids in decks_by_scope.items():
        allowed = set(col.decks.deck_and_child_ids(scope)) if scope else None
        for deck_id in deck_ids:
            for candidate in [deck_id, *(parent["id"] for parent in col.decks.parents(deck_id))]:
                if allowed is None or candidate in allowed:
                    clickable.setdefault(candidate, set()).add(deck_id)

    names = set()
    for deck_id, studied in clickable.items():
        options = col.decks.config_dict_for_deck_id(deck_id)
        gather = options.get("newGatherPriority", _GATHER_BY_DECK)
        gathers_in_order = gather == _GATHER_BY_POSITION or (gather == _GATHER_BY_DECK and len(studied) == 1)
        keeps_order = options.get("newSortOrder", _SORT_BY_CARD_TYPE) in (_SORT_BY_CARD_TYPE, _SORT_AS_GATHERED)
        if not (gathers_in_order and keeps_order):
            names.add(options["name"])
    return sorted(names)
