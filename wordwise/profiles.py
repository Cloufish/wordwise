"""Choose which profile applies to a note, by note type and deck."""

from __future__ import annotations

from typing import Dict, Iterable, List, Optional, Sequence, Set

from . import dictionary, languages

# A card studied in a filtered deck still belongs to its home deck.
_HOME_DECK = "case when odid then odid else did end"


def same_scope(a: dict, b: dict) -> bool:
    """True if both profiles cover the same note type and deck, so one is never used."""
    return a["note_type"] == b["note_type"] and (a.get("deck_id") or None) == (b.get("deck_id") or None)


def title(profile: dict) -> str:
    """The name of a profile, or else its language."""
    return profile.get("name") or languages.get(profile.get("gender_language") or dictionary.DEFAULT_LANGUAGE).name


def listed(items: Sequence[str]) -> str:
    """["image", "gender", "IPA"] -> "image, gender and IPA"."""
    return " and ".join(part for part in (", ".join(items[:-1]), *items[-1:]) if part)


_FILLS = {
    "frequency_field": "frequency",
    "image_field": "image",
    "gender_field": "gender",
    "ipa_field": "IPA",
    "forms_field_1": "irregular forms",
    "forms_field_2": "irregular forms",
    "forms_field_3": "irregular forms",
    "audio_field": "pronunciation",
    "translation_field": "translation",
}


def fills(profile: dict) -> str:
    """What a profile fills in, e.g. "Fills image, gender and IPA"."""
    return "Fills " + listed(list(dict.fromkeys(name for key, name in _FILLS.items() if profile.get(key))))


def about(profile: dict, problem: str) -> str:
    """The problem, along with the name of the profile it's about if that has one."""
    return f'Profile "{profile["name"]}": {problem}' if profile.get("name") else problem


def home_decks_by_note(col, notetype_id: int) -> Dict[int, Set[int]]:
    rows = col.db.all(
        f"select nid, {_HOME_DECK} from cards where nid in (select id from notes where mid = ?)", notetype_id
    )
    result: Dict[int, Set[int]] = {}
    for note_id, deck_id in rows:
        result.setdefault(note_id, set()).add(deck_id)
    return result


class ProfileFinder:
    """Picks the profile with the most specific deck that contains the note.

    A profile with a deck covers that deck and its sub-decks; one without covers
    every deck, and so serves as the fallback.
    """

    def __init__(self, col, all_profiles: List[dict]):
        self._col = col
        # Profiles that can't be used because their deck is gone.
        self.problems: List[str] = []
        # (depth, covered deck IDs or None for all, profile), most specific first
        self._scopes: list = []
        for profile in all_profiles:
            deck_id = profile.get("deck_id")
            if not deck_id:
                self._scopes.append((-1, None, profile))
                continue
            name = col.decks.name_if_exists(deck_id)
            if name is None:
                problem = f'The deck chosen for note type "{profile["note_type"]}" no longer exists'
                self.problems.append(about(profile, problem))
                continue
            self._scopes.append((name.count("::"), set(col.decks.deck_and_child_ids(deck_id)), profile))
        self._scopes.sort(key=lambda scope: -scope[0])

    def find(self, note_type_name: str, deck_ids: Iterable[int]) -> Optional[dict]:
        deck_ids = set(deck_ids)
        for _, covered, profile in self._scopes:
            if profile["note_type"] == note_type_name and (covered is None or covered & deck_ids):
                return profile
        return None

    def for_note(self, note, adding_to_deck: Optional[int] = None) -> Optional[dict]:
        """`adding_to_deck` is the target deck of a note that has no cards yet."""
        deck_ids = self._col.db.list(f"select {_HOME_DECK} from cards where nid = ?", note.id) if note.id else []
        if not deck_ids and adding_to_deck:
            deck_ids = [adding_to_deck]
        return self.find(note.note_type()["name"], deck_ids)
