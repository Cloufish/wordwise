"""Image search/download for the Wordwise add-on: Pexels primary, Pixabay fallback."""

from __future__ import annotations

import json
import math
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

from . import languages, net, storage

PEXELS_SEARCH_URL = "https://api.pexels.com/v1/search"
PIXABAY_SEARCH_URL = "https://pixabay.com/api/"

# Pexels allows 200 searches an hour, and ends API access for "attempting to work
# around the rate limit" (https://www.pexels.com/api/documentation/). It doesn't say
# when its hour starts, so we stay below the limit in any 60 minutes, with a margin.
PEXELS_HOURLY_LIMIT = 180

# Pixabay rejects per_page below 3, even though we only use the first result.
_PIXABAY_MIN_PER_PAGE = 3
# Pixabay also rejects longer searches. Pexels documents no maximum.
_MAX_QUERY_LENGTH = 100

# The key is wrong or blocked, or there were too many requests.
_REFUSED = (401, 403, 429)


@dataclass
class ImageResult:
    data: Optional[bytes] = None
    # Why a provider had no image. Also set if the other one did.
    error: Optional[str] = None
    # Every provider asked answered that it has no such image.
    not_found: bool = False
    # Providers ("pexels", "pixabay") that shouldn't be asked again for now.
    refused_by: List[str] = field(default_factory=list)


class _RateLimiter:
    """Paces calls to at most one per `min_interval` seconds, across threads."""

    def __init__(self, min_interval: float):
        self._min_interval = min_interval
        self._lock = threading.Lock()
        self._last_at = 0.0

    def wait(self) -> None:
        with self._lock:
            remaining = self._last_at + self._min_interval - time.monotonic()
            if remaining > 0:
                time.sleep(remaining)
            self._last_at = time.monotonic()


class _HourlyLimit:
    """Counts requests in the last 60 minutes, also across restarts of Anki."""

    def __init__(self, limit: int, file_name: str):
        self._limit = limit
        self._file_name = file_name
        self._times: Optional[List[float]] = None
        self._lock = threading.Lock()

    def _recent(self) -> List[float]:
        if self._times is None:
            self._times = storage.read(self._file_name, [])
        now = time.time()
        self._times = [t for t in self._times if now - 3600 < t <= now]
        return self._times

    def seconds_until(self, requests: int) -> float:
        now = time.time()
        with self._lock:
            times = list(self._recent())
        for _ in range(requests):
            times.append(max(now, times[-self._limit] + 3600) if len(times) >= self._limit else now)
        return times[-1] - now

    def count(self) -> None:
        with self._lock:
            self._recent().append(time.time())
            try:
                storage.write(self._file_name, self._times)
            except OSError:
                pass  # The limit still holds until Anki is closed.


_pexels_limit = _HourlyLimit(PEXELS_HOURLY_LIMIT, "pexels_searches.json")
_pexels_rate_limiter = _RateLimiter(1.0)
# One search at a time, so that fetches running at once can't exceed the limit together.
_pexels_lock = threading.Lock()

# Pixabay allows up to 100 requests per 60 seconds per key; paced conservatively to
# ~1/second. It's only a fallback for when Pexels finds nothing: it asks not to get
# "lots of automated queries" (https://pixabay.com/api/docs/). Only each provider's
# search endpoint is rate-limited (per their docs) — the CDN image download
# afterwards isn't, so it isn't throttled.
_pixabay_rate_limiter = _RateLimiter(1.0)


def pexels_wait(searches: int = 1) -> float:
    """Seconds until the hourly limit allows this many more Pexels searches."""
    return _pexels_limit.seconds_until(searches)


def _ask(provider: str, request: urllib.request.Request) -> Tuple[dict, Optional[ImageResult]]:
    """Return the provider's reply, or else a result saying what went wrong."""
    name = provider.capitalize()
    try:
        with net.open_url(request) as response:
            return json.loads(response.read().decode("utf-8")), None
    except urllib.error.HTTPError as e:
        body = ""
        try:
            body = e.read().decode("utf-8", errors="replace")[:200]
        except Exception:
            pass
        refused_by = [provider] if e.code in _REFUSED else []
        return {}, ImageResult(error=f"{name} search HTTP {e.code}: {body or e.reason}", refused_by=refused_by)
    except urllib.error.URLError as e:
        return {}, ImageResult(error=f"network error reaching {name}: {e.reason}")
    except Exception as e:
        return {}, ImageResult(error=f"unexpected error calling {name}: {e!r}")


def _download(image_url: str) -> ImageResult:
    data, error = net.download(image_url, "image")
    return ImageResult(data=data, error=error)


def _search_pexels(query: str, api_key: str, locale: str) -> ImageResult:
    if not api_key:
        return ImageResult(error="no Pexels API key configured")
    wait = pexels_wait()
    if wait > 0:
        minutes = math.ceil(wait / 60)
        return ImageResult(error=f"limit of {PEXELS_HOURLY_LIMIT} searches an hour reached, try again in {minutes} min")

    parameters = {"query": query, "per_page": 1, "orientation": "landscape"}
    if locale:
        parameters["locale"] = locale
    request = urllib.request.Request(
        f"{PEXELS_SEARCH_URL}?{urllib.parse.urlencode(parameters)}",
        headers={"Authorization": api_key, "User-Agent": net.USER_AGENT},
    )
    _pexels_rate_limiter.wait()
    _pexels_limit.count()
    data, failure = _ask("pexels", request)
    if failure:
        return failure

    photos = data.get("photos")
    if not photos:
        return ImageResult(error="Pexels returned no results for this word", not_found=photos == [])

    src = photos[0].get("src", {})
    image_url = src.get("medium") or src.get("small") or src.get("original")
    if not image_url:
        return ImageResult(error="Pexels result had no usable image URL")
    return _download(image_url)


def _search_pixabay(query: str, api_key: str, language: str) -> ImageResult:
    if not api_key:
        return ImageResult(error="no Pixabay API key configured")

    parameters = {
        "key": api_key,
        "q": query,
        "image_type": "photo",
        "orientation": "horizontal",
        "safesearch": "true",
        "per_page": _PIXABAY_MIN_PER_PAGE,
    }
    if language:
        parameters["lang"] = language
    request = urllib.request.Request(
        f"{PIXABAY_SEARCH_URL}?{urllib.parse.urlencode(parameters)}",
        headers={"User-Agent": net.USER_AGENT},
    )
    _pixabay_rate_limiter.wait()
    data, failure = _ask("pixabay", request)
    if failure:
        return failure

    hits = data.get("hits")
    if not hits:
        return ImageResult(error="Pixabay returned no results for this word", not_found=hits == [])

    image_url = hits[0].get("webformatURL") or hits[0].get("largeImageURL")
    if not image_url:
        return ImageResult(error="Pixabay result had no usable image URL")
    return _download(image_url)


def _shorten(query: str) -> str:
    if len(query) <= _MAX_QUERY_LENGTH:
        return query
    # Cut between words, unless there are none (as in Japanese).
    return query[: _MAX_QUERY_LENGTH + 1].rsplit(" ", 1)[0][:_MAX_QUERY_LENGTH]


def search_and_download(query: str, pexels_api_key: str, pixabay_api_key: str, language: str = "") -> ImageResult:
    """Search for an image: Pexels first, Pixabay as a fallback if Pexels finds
    nothing (missing key, limit reached, no results, or a request error).

    `language` is the code of the language the query is in. Without it, both sites
    expect English.

    If neither has one, the result's error describes why each one failed, so
    failures are never silent.

    Note: both providers' terms require downloading images before use rather
    than hotlinking their URLs — this function already does that (the caller
    embeds the returned bytes into the collection's media folder via
    save_to_media).
    """
    query = _shorten(query)
    if not query:
        return ImageResult(error="no word to search for")

    with _pexels_lock:
        pexels = _search_pexels(query, pexels_api_key, languages.get(language).pexels)
    if pexels.data:
        return pexels
    pixabay = _search_pixabay(query, pixabay_api_key, languages.get(language).pixabay)

    errors = [f"Pexels: {pexels.error}"]
    if pixabay.error:
        errors.append(f"Pixabay fallback: {pixabay.error}")
    asked = [result for result, key in ((pexels, pexels_api_key), (pixabay, pixabay_api_key)) if key]
    return ImageResult(
        data=pixabay.data,
        error="; ".join(errors),
        not_found=bool(asked) and all(result.not_found for result in asked),
        refused_by=pexels.refused_by + pixabay.refused_by,
    )


def save_to_media(col, word: str, image_bytes: bytes) -> str:
    """Save image bytes into the collection's media folder, return the filename."""
    safe_word = "".join(c for c in word if c.isalnum()) or "wordwise"
    desired_name = f"wordwise_{safe_word}_{int(time.time() * 1000)}.jpg"
    return col.media.write_data(desired_name, image_bytes)
