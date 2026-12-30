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

# For each site. Pexels allows 200 searches an hour, and ends API access for "attempting
# to work around the rate limit" (https://www.pexels.com/api/documentation/). It doesn't
# say when its hour starts, so we stay below the limit in any 60 minutes, with a margin.
# Pixabay allows 100 a minute, but asks not to get "lots of automated queries"
# (https://pixabay.com/api/docs/), so it gets no more than Pexels.
HOURLY_LIMIT = 180

# Pixabay rejects per_page below 3, even though we only use the first result.
_PIXABAY_MIN_PER_PAGE = 3
# Pixabay also rejects longer searches. Pexels documents no maximum.
_MAX_QUERY_LENGTH = 100

# The key is wrong or blocked, or there were too many requests.
_REFUSED = (401, 403, 429)
# Pixabay answers to a wrong key with status 400, as to any other mistake in a request.
_WRONG_KEY = "api key"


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


class _Site:
    """Keeps the searches on one site within its limits. Only searches are limited (per
    the sites' docs), downloading the image afterwards isn't."""

    def __init__(self, provider: str):
        self.limit = _HourlyLimit(HOURLY_LIMIT, f"{provider}_searches.json")
        self.rate_limiter = _RateLimiter(1.0)
        # Fetches running at once must not exceed the limit together.
        self._lock = threading.Lock()

    def start_search(self) -> float:
        """Returns 0 if a search may be sent now, or else the seconds until then."""
        with self._lock:
            wait = self.limit.seconds_until(1)
            if wait <= 0:
                self.rate_limiter.wait()
                self.limit.count()
            return max(wait, 0)


_sites = {provider: _Site(provider) for provider in ("pexels", "pixabay")}


def first_site(cfg: dict) -> str:
    """The provider that is asked for every image; empty without a key."""
    return next((provider for provider in _sites if cfg[f"{provider}_api_key"]), "")


def wait(cfg: dict, searches: int = 1) -> float:
    """Seconds until the hourly limit allows this many more searches on the first site."""
    provider = first_site(cfg)
    return _sites[provider].limit.seconds_until(searches) if provider else 0


def _ask(provider: str, request: urllib.request.Request) -> Tuple[dict, Optional[ImageResult]]:
    """Return the provider's reply, or else a result saying what went wrong."""
    seconds = _sites[provider].start_search()
    if seconds:
        minutes = math.ceil(seconds / 60)
        return {}, ImageResult(error=f"limit of {HOURLY_LIMIT} searches an hour reached, try again in {minutes} min")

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
        is_refused = e.code in _REFUSED or (e.code == 400 and _WRONG_KEY in body.lower())
        refused_by = [provider] if is_refused else []
        return {}, ImageResult(error=f"{name} search HTTP {e.code}: {body or e.reason}", refused_by=refused_by)
    except urllib.error.URLError as e:
        return {}, ImageResult(error=f"network error reaching {name}: {e.reason}")
    except Exception as e:
        return {}, ImageResult(error=f"unexpected error calling {name}: {e!r}")


def _download(image_url: str) -> ImageResult:
    data, error = net.download(image_url, "image")
    return ImageResult(data=data, error=error)


def _search_pexels(query: str, api_key: str, locale: str) -> ImageResult:
    parameters = {"query": query, "per_page": 1, "orientation": "landscape"}
    if locale:
        parameters["locale"] = locale
    request = urllib.request.Request(
        f"{PEXELS_SEARCH_URL}?{urllib.parse.urlencode(parameters)}",
        headers={"Authorization": api_key, "User-Agent": net.USER_AGENT},
    )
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
    """Search for an image: Pexels first, Pixabay if there is no key for Pexels or it
    has nothing (limit reached, no results, or a request error).

    `language` is the code of the language the query is in. Without it, both sites
    expect English.

    If neither has one, the result's error describes why each one asked failed, so
    failures are never silent.

    Note: both providers' terms require downloading images before use rather
    than hotlinking their URLs — this function already does that (the caller
    embeds the returned bytes into the collection's media folder via
    save_to_media).
    """
    query = _shorten(query)
    if not query:
        return ImageResult(error="no word to search for")

    names = languages.get(language)
    asked = {}
    if pexels_api_key:
        asked["Pexels"] = _search_pexels(query, pexels_api_key, names.pexels)
    if pixabay_api_key and not any(result.data for result in asked.values()):
        asked["Pixabay"] = _search_pixabay(query, pixabay_api_key, names.pixabay)
    if not asked:
        return ImageResult(error="no Pexels or Pixabay API key configured")

    results = list(asked.values())
    return ImageResult(
        data=results[-1].data,
        error="; ".join(f"{name}: {result.error}" for name, result in asked.items() if result.error) or None,
        not_found=all(result.not_found for result in results),
        refused_by=[provider for result in results for provider in result.refused_by],
    )


def save_to_media(col, word: str, image_bytes: bytes) -> str:
    """Save image bytes into the collection's media folder, return the filename."""
    safe_word = "".join(c for c in word if c.isalnum()) or "wordwise"
    desired_name = f"wordwise_{safe_word}_{int(time.time() * 1000)}.jpg"
    return col.media.write_data(desired_name, image_bytes)
