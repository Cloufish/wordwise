"""Find notes whose Wordwise target fields are still blank."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List

from . import fetcher, frequency, profiles
from .fetcher import AUDIO, FREQUENCY, GENDER, IMAGE
from .misses import Misses


@dataclass
class ScanResult:
    note_ids: List[int] = field(default_factory=list)
    # Field name -> number of notes where it is blank.
    blank_counts: Dict[str, int] = field(default_factory=dict)
    image_lookups: int = 0
    audio_lookups: int = 0
    # Blank fields left out, because a recent search found nothing...
    known_misses: int = 0
    # ...or because the frequency list doesn't have the word.
    not_in_list: int = 0
    # Profiles that could not be scanned, and why.
    problems: List[str] = field(default_factory=list)


def find_incomplete_notes(col, cfg: dict, misses: Misses) -> ScanResult:
    result = ScanResult()
    finder = profiles.ProfileFinder(col, cfg["profiles"])
    result.problems.extend(finder.problems)

    for note_type_name in dict.fromkeys(profile["note_type"] for profile in cfg["profiles"]):
        notetype = col.models.by_name(note_type_name)
        if notetype is None:
            result.problems.append(f'Note type "{note_type_name}" no longer exists')
            continue
        names = col.models.field_names(notetype)
        decks = profiles.home_decks_by_note(col, notetype["id"])

        # Reading rows directly keeps scanning large collections fast.
        rows = col.db.all("select id, flds from notes where mid = ? order by id", notetype["id"])
        for note_id, joined in rows:
            profile = finder.find(note_type_name, decks.get(note_id, ()))
            if profile is None:
                continue
            missing = fetcher.missing_fields(profile, names)
            if missing:
                for name in missing:
                    problem = profiles.about(profile, f'Note type "{note_type_name}" has no field "{name}"')
                    if problem not in result.problems:
                        result.problems.append(problem)
                continue

            values = dict(zip(names, joined.split("\x1f")))
            blank = [t for t in _fillable_targets(profile, cfg) if fetcher.is_blank(values[profile[f"{t}_field"]])]
            word = fetcher.plain_text(values[profile["word_field"]]) if blank else ""
            if not word:
                continue

            query = fetcher.image_query(values, profile)
            due = []
            for target in blank:
                if target == FREQUENCY and frequency.lookup(word, profile["frequency_list_path"]) is None:
                    result.not_in_list += 1
                elif misses.is_known(fetcher.miss_key(target, profile, cfg, word, query)):
                    result.known_misses += 1
                else:
                    due.append(target)
            if not due:
                continue
            result.note_ids.append(note_id)
            result.image_lookups += IMAGE in due
            result.audio_lookups += AUDIO in due
            for target in due:
                name = profile[f"{target}_field"]
                result.blank_counts[name] = result.blank_counts.get(name, 0) + 1

    return result


def _fillable_targets(profile: dict, cfg: dict) -> List[str]:
    """What could be fetched for this profile: without an API key, some can't be."""
    targets = [FREQUENCY]
    if cfg["pexels_api_key"] or cfg["pixabay_api_key"]:
        targets.append(IMAGE)
    if profile.get("gender_field"):
        targets.append(GENDER)
    if profile.get("audio_field") and cfg["forvo_api_key"]:
        targets.append(AUDIO)
    return targets
