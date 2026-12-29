"""Translates sentences with DeepL (https://developers.deepl.com/docs)."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from typing import NamedTuple, Optional

from . import languages, net

# DeepL's figure for its free plan.
FREE_CHARACTERS_PER_MONTH = 500_000

# DeepL wants to know which variant of these to translate to.
_VARIANTS = {"EN": "EN-US", "PT": "PT-PT", "ZH": "ZH-HANS"}
# "Too many requests in a short period": worth another try.
_BUSY = (429, 529)
_WAITS = (1, 2, 4)


class Translation(NamedTuple):
    text: str = ""
    error: Optional[str] = None
    # The next sentence would be refused as well.
    refused: bool = False


def translate(sentence: str, source_language: str, target_language: str, api_key: str) -> Translation:
    if not api_key:
        return Translation(error="no DeepL API key configured")
    if not target_language:
        return Translation(error="no language to translate to configured")

    source, target = languages.base(source_language).upper(), target_language.upper()
    body = {"text": [sentence], "source_lang": source, "target_lang": _VARIANTS.get(target, target)}
    host = "api-free.deepl.com" if api_key.endswith(":fx") else "api.deepl.com"
    request = urllib.request.Request(
        f"https://{host}/v2/translate",
        data=json.dumps(body).encode(),
        headers={
            "Authorization": f"DeepL-Auth-Key {api_key}",
            "Content-Type": "application/json",
            "User-Agent": net.USER_AGENT,
        },
    )
    for wait in (*_WAITS, None):
        try:
            with net.open_url(request) as response:
                return Translation(json.loads(response.read().decode("utf-8"))["translations"][0]["text"])
        except urllib.error.HTTPError as e:
            if e.code in _BUSY and wait is not None:
                time.sleep(wait)
                continue
            return _failure(e)
        except urllib.error.URLError as e:
            return Translation(error=f"network error reaching DeepL: {e.reason}")
        except Exception as e:
            return Translation(error=f"unexpected error calling DeepL: {e!r}")
    raise AssertionError("unreachable")


def _failure(e: urllib.error.HTTPError) -> Translation:
    if e.code == 403:
        reason = "the API key was not accepted"
    elif e.code == 456:
        reason = "this month's characters are used up"
    elif e.code in _BUSY:
        reason = "too many requests, try again later"
    else:
        try:
            reason = json.loads(e.read().decode("utf-8"))["message"]
        except Exception:
            reason = e.reason
    return Translation(error=f"DeepL HTTP {e.code}: {reason}", refused=e.code < 500 or e.code in _BUSY)
