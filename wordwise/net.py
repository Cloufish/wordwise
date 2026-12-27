"""Shared HTTP helpers for Wordwise's outbound lookups (Pixabay, Wiktionary)."""

from __future__ import annotations

import ssl
import urllib.error
import urllib.request
from typing import Optional, Tuple

# Python's default urllib User-Agent ("Python-urllib/x.y") is commonly blocked by
# Cloudflare's WAF (a problem observed with the previous image provider, Pexels,
# which returned a 403 "error code 1010" for it) before the request ever reaches
# the API. It's also discouraged by Wikimedia's API etiquette policy for the
# Wiktionary API. A normal, identifying UA avoids both.
USER_AGENT = "Mozilla/5.0 (compatible; Wordwise-Anki-Addon/0.1)"

try:
    import certifi

    _SSL_CONTEXT = ssl.create_default_context(cafile=certifi.where())
except ImportError:
    _SSL_CONTEXT = None


def is_network_error(error: Optional[str]) -> bool:
    """Whether a lookup's error says that the site couldn't be reached at all."""
    return "network error" in (error or "")


def open_url(request_or_url, timeout: int = 15):
    return urllib.request.urlopen(request_or_url, timeout=timeout, context=_SSL_CONTEXT)


def download(url: str, what: str) -> Tuple[Optional[bytes], Optional[str]]:
    """Return (content, error_reason); `what` names the file in error messages."""
    try:
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with open_url(request) as response:
            data = response.read()
    except urllib.error.HTTPError as e:
        return None, f"{what} download HTTP {e.code}: {e.reason}"
    except urllib.error.URLError as e:
        return None, f"network error downloading {what}: {e.reason}"
    except Exception as e:
        return None, f"unexpected error downloading {what}: {e!r}"
    if not data:
        return None, f"{what} download was empty"
    return data, None
