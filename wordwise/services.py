"""Which online services need a key, and which profiles are waiting for one."""

from __future__ import annotations

from typing import Dict, List, NamedTuple, Tuple

from . import profiles


class _Service(NamedTuple):
    name: str
    # What stays blank without it.
    fills: str
    # Profile key of the field that needs it.
    field: str
    # Any one of these settings is enough.
    keys: Tuple[str, ...]


_SERVICES = {
    # Pexels has paused new keys, so people without a key are sent to Pixabay.
    "pixabay": _Service("Pixabay", "images", "image_field", ("pixabay_api_key", "pexels_api_key")),
    "forvo": _Service("Forvo", "pronunciations", "audio_field", ("forvo_api_key",)),
    "deepl": _Service("DeepL", "translations", "translation_field", ("deepl_api_key",)),
}


def missing_keys(all_profiles: List[dict], cfg: dict) -> Dict[str, List[str]]:
    """Service -> titles of the profiles that use it, for each service without a key."""
    waiting = {}
    for service, (_, _, field, keys) in _SERVICES.items():
        users = [profiles.title(profile) for profile in all_profiles if profile.get(field)]
        if users and not any(cfg.get(key) for key in keys):
            waiting[service] = users
    return waiting


def describe_missing(waiting: Dict[str, List[str]]) -> str:
    if not waiting:
        return ""
    services = [_SERVICES[service] for service in waiting]
    blank = profiles.listed([service.fills for service in services]).capitalize()
    names = profiles.listed([service.name for service in services])
    keys = f"a {names} key" if len(services) == 1 else f"keys for {names}"
    return f"{blank} stay blank until you add {keys}."
