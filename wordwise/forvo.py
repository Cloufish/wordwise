"""Word pronunciations from Forvo (https://forvo.com), via its API.

Needs an API key from https://api.forvo.com/plans-and-pricing/. Values are passed
as path segments, and a rejected request (bad key, daily limit reached) is an HTTP
4xx whose body is a JSON list of messages. Audio links expire after two hours, so
the audio itself is saved rather than its link.
"""

from __future__ import annotations

import json
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Optional

from . import languages, net, storage

API_BASE = "https://apifree.forvo.com"

# Our own cap, below the 500 requests/day of Forvo's Non-Profit plan. Downloads
# count as well as lookups, because Forvo may bill both.
DAILY_LIMIT = 300
_REQUESTS_PER_WORD = 2

_USAGE_FILE = "forvo_usage.json"

# One word at a time, so that fetches running at once can't exceed the limit together.
_lock = threading.Lock()


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _today() -> str:
    """The current Forvo day, which starts at 22:00 UTC."""
    return (_now() + timedelta(hours=2)).date().isoformat()


def _requests_used() -> int:
    usage = storage.read(_USAGE_FILE, {})
    return usage["used"] if usage.get("day") == _today() else 0


def requests_left() -> int:
    return max(0, DAILY_LIMIT - _requests_used())


def _count_request() -> None:
    storage.write(_USAGE_FILE, {"day": _today(), "used": _requests_used() + 1})


@dataclass
class Pronunciation:
    audio: Optional[bytes] = None
    username: str = ""
    error: Optional[str] = None
    # Forvo answered that nobody has pronounced the word yet.
    not_found: bool = False
    # Forvo refused the request or our daily cap is reached: don't ask for more words.
    rejected: bool = False


def _error_message(e: urllib.error.HTTPError) -> str:
    try:
        body = e.read().decode("utf-8", errors="replace")
    except Exception:
        return str(e.reason)
    try:
        messages = json.loads(body)
        if isinstance(messages, list) and messages:
            return " ".join(str(m) for m in messages)[:200]
    except ValueError:
        pass
    return str(e.reason)


def search_and_download(word: str, language_code: str, api_key: str) -> Pronunciation:
    """Fetch the best-rated pronunciation of `word`. On failure `error` says why."""
    with _lock:
        return _search_and_download(word, language_code, api_key)


def _search_and_download(word: str, language_code: str, api_key: str) -> Pronunciation:
    if not api_key:
        return Pronunciation(error="no Forvo API key configured")
    # Forvo doesn't tell regions apart by code: Brazilian Portuguese is "pt" as well.
    language_code = languages.base((language_code or "").strip())
    if not language_code:
        return Pronunciation(error="no pronunciation language configured")

    if requests_left() < _REQUESTS_PER_WORD:
        return Pronunciation(
            error=f"Wordwise's limit of {DAILY_LIMIT} Forvo requests a day is reached (resets at 22:00 UTC)",
            rejected=True,
        )
    # Counted before sending; if the count can't be saved, the cap can't be kept.
    try:
        _count_request()
    except OSError as e:
        return Pronunciation(error=f"could not save the Forvo usage count: {e}", rejected=True)

    segments = (
        "key", api_key, "format", "json", "action", "word-pronunciations",
        "word", word, "language", language_code, "order", "rate-desc", "limit", "1",
    )  # fmt: skip
    url = API_BASE + "/" + "/".join(urllib.parse.quote(s, safe="") for s in segments)
    request = urllib.request.Request(url, headers={"User-Agent": net.USER_AGENT})
    try:
        with net.open_url(request) as response:
            data = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        return Pronunciation(error=f"Forvo HTTP {e.code}: {_error_message(e)}", rejected=400 <= e.code < 500)
    except urllib.error.URLError as e:
        return Pronunciation(error=f"network error reaching Forvo: {e.reason}")
    except Exception as e:
        return Pronunciation(error=f"unexpected error calling Forvo: {e!r}")

    items = data.get("items") if isinstance(data, dict) else None
    if items == []:
        return Pronunciation(error=f"Forvo has no pronunciation of '{word}' ({language_code})", not_found=True)
    try:
        audio_url, username = items[0]["pathmp3"], items[0].get("username")
    except (TypeError, LookupError):
        return Pronunciation(error="Forvo sent a reply that Wordwise doesn't understand")

    try:
        _count_request()
    except OSError as e:
        return Pronunciation(error=f"could not save the Forvo usage count: {e}", rejected=True)
    audio, error = net.download(audio_url, "pronunciation")
    return Pronunciation(audio=audio, username=username or "", error=error)


def save_to_media(col, word: str, pronunciation: Pronunciation) -> str:
    """Save the MP3 into the media folder, crediting the speaker in its name."""
    safe_word = "".join(c for c in word if c.isalnum()) or "wordwise"
    speaker = "".join(c for c in pronunciation.username if c.isalnum()) or "unknown"
    desired_name = f"wordwise_{safe_word}_forvo_{speaker}_{int(time.time() * 1000)}.mp3"
    return col.media.write_data(desired_name, pronunciation.audio)
