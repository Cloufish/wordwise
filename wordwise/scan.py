"""Find notes whose Wordwise target fields are still blank."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List

from . import fetcher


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
    has_image_key = bool(cfg["pexels_api_key"] or cfg["pixabay_api_key"])
    seen = set()

    for profile in cfg["profiles"]:
        note_type_name = profile["note_type"]
        # Fetching uses the first profile for a note type, so scan only that one.
        if note_type_name in seen:
            continue
        seen.add(note_type_name)

        notetype = col.models.by_name(note_type_name)
        if notetype is None:
            result.problems.append(f'Note type "{note_type_name}" no longer exists')
            continue
        names = col.models.field_names(notetype)
        missing = fetcher.missing_fields(profile, names)
        if missing:
            result.problems.extend(f'Note type "{note_type_name}" has no field "{name}"' for name in missing)
            continue

        image_field = profile["image_field"]
        targets = [profile["frequency_field"]]
        # Without a key no image can be fetched, so a blank one isn't fillable.
        if has_image_key:
            targets.append(image_field)
        if profile.get("gender_field"):
            targets.append(profile["gender_field"])
        audio_field = profile.get("audio_field")
        if audio_field and cfg.get("forvo_api_key"):
            targets.append(audio_field)

        # Reading rows directly keeps scanning large collections fast.
        rows = col.db.all("select id, flds from notes where mid = ? order by id", notetype["id"])
        for note_id, joined in rows:
            values = dict(zip(names, joined.split("\x1f")))
            blank = [name for name in targets if fetcher.is_blank(values[name])]
            if not blank or not fetcher.plain_text(values[profile["word_field"]]):
                continue
            result.note_ids.append(note_id)
            for name in blank:
                result.blank_counts[name] = result.blank_counts.get(name, 0) + 1
            if image_field in blank:
                result.image_lookups += 1
            if audio_field in blank:
                result.audio_lookups += 1

    return result
