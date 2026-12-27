"""Find notes whose Wordwise target fields are still blank."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List

from . import fetcher, profiles


@dataclass
class ScanResult:
    note_ids: List[int] = field(default_factory=list)
    # Field name -> number of notes where it is blank.
    blank_counts: Dict[str, int] = field(default_factory=dict)
    image_lookups: int = 0
    audio_lookups: int = 0
    # Profiles that could not be scanned, and why.
    problems: List[str] = field(default_factory=list)


def find_incomplete_notes(col, cfg: dict) -> ScanResult:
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
                    problem = f'Note type "{note_type_name}" has no field "{name}"'
                    if problem not in result.problems:
                        result.problems.append(problem)
                continue

            values = dict(zip(names, joined.split("\x1f")))
            blank = [name for name in _fillable_fields(profile, cfg) if fetcher.is_blank(values[name])]
            if not blank or not fetcher.plain_text(values[profile["word_field"]]):
                continue
            result.note_ids.append(note_id)
            for name in blank:
                result.blank_counts[name] = result.blank_counts.get(name, 0) + 1
            if profile["image_field"] in blank:
                result.image_lookups += 1
            if profile.get("audio_field") in blank:
                result.audio_lookups += 1

    return result


def _fillable_fields(profile: dict, cfg: dict) -> List[str]:
    """Target fields that could be fetched: without an API key, some can't be."""
    fields = [profile["frequency_field"]]
    if cfg["pexels_api_key"] or cfg["pixabay_api_key"]:
        fields.append(profile["image_field"])
    if profile.get("gender_field"):
        fields.append(profile["gender_field"])
    if profile.get("audio_field") and cfg.get("forvo_api_key"):
        fields.append(profile["audio_field"])
    return fields
