"""Make wordwise's submodules importable without a running Anki GUI.

wordwise/__init__.py adds menu items to Anki's main window on import, so a bare
package stands in for it here.
"""

import importlib
import io
import json
import re
import sys
import types
import urllib.error
import urllib.parse
from pathlib import Path

import anki.lang
import pytest
from anki.collection import Collection

_package = types.ModuleType("wordwise")
_package.__path__ = [str(Path(__file__).resolve().parent.parent / "wordwise")]
sys.modules["wordwise"] = _package

from wordwise import images, net, storage  # noqa: E402

# Anki does this at startup; anki.utils.strip_html depends on it.
anki.lang.set_lang("en_US")


@pytest.fixture
def col(tmp_path):
    collection = Collection(str(tmp_path / "test.anki2"))
    yield collection
    collection.close()


@pytest.fixture
def profile(tmp_path):
    path = tmp_path / "de.txt"
    path.write_text("und 500\nhaus 123\n", encoding="utf-8")
    return {
        "note_type": "Test",
        "word_field": "Word",
        "frequency_field": "Frequency",
        "image_field": "Image",
        "image_search_field": "",
        "gender_field": "Gender",
        "gender_language": "de",
        "frequency_list_path": str(path),
    }


@pytest.fixture(autouse=True)
def user_files(monkeypatch, tmp_path):
    monkeypatch.setattr(storage, "FOLDER", tmp_path / "user_files")
    return tmp_path / "user_files"


@pytest.fixture(autouse=True)
def api(monkeypatch):
    """Fake network: set api["response"] to a dict, or an exception to raise.

    It can also be a function that gets the word and returns one of those. Wiktionary's
    pages come from api["pages"], by title.
    """
    state = {
        "response": {"entries": [{"partOfSpeech": "noun", "senses": [{"tags": ["neuter"]}]}]},
        "pages": {},
        "urls": [],
    }

    def open_url(request, timeout=15):
        state["urls"].append(request.full_url)
        word = urllib.parse.unquote(re.split("[/=]", request.full_url)[-1])
        if "wiktionary.org" in request.full_url:
            page = state["pages"].get(word) or urllib.error.HTTPError("http://x", 404, "Not Found", {}, None)
            if isinstance(page, Exception):
                raise page
            return io.BytesIO(page.encode())
        response = state["response"](word) if callable(state["response"]) else state["response"]
        if isinstance(response, Exception):
            raise response
        return io.BytesIO(json.dumps(response).encode())

    monkeypatch.setattr(net, "open_url", open_url)
    monkeypatch.setattr(images, "search_and_download", lambda *args: images.ImageResult(data=b"jpeg"))
    return state


class Clock:
    """Stands in for the time module: sleeping takes no real time."""

    def __init__(self):
        self.now = 1_800_000_000.0
        self.slept = 0.0

    def time(self):
        return self.now

    monotonic = time

    def sleep(self, seconds):
        self.now += seconds
        self.slept += seconds


class ImageSites:
    """Fake Pexels and Pixabay. Set a reply to a dict, an HTTP status or an exception."""

    def __init__(self, clock):
        self.clock = clock
        self.pexels = {"photos": [{"src": {"medium": "https://images.pexels.com/1.jpg"}}]}
        self.pixabay = {"hits": [{"webformatURL": "https://cdn.pixabay.com/1.jpg"}]}
        # (time, URL) of each search
        self.pexels_searches = []
        self.pixabay_searches = []

    def open_url(self, request, timeout=15):
        url = request.full_url
        if url.startswith("https://api.pexels.com/"):
            self.pexels_searches.append((self.clock.now, url))
            return self._reply(self.pexels)
        if url.startswith("https://pixabay.com/api/"):
            self.pixabay_searches.append((self.clock.now, url))
            return self._reply(self.pixabay)
        return io.BytesIO(b"image from " + url.encode())

    def _reply(self, reply):
        if isinstance(reply, int):
            raise urllib.error.HTTPError("https://x", reply, "error", {}, io.BytesIO(b""))
        if isinstance(reply, Exception):
            raise reply
        return io.BytesIO(json.dumps(reply).encode())

    def most_pexels_searches_in_an_hour(self):
        times = [t for t, _ in self.pexels_searches]
        return max(sum(start <= t < start + 3600 for t in times) for start in times)


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def restart_images(monkeypatch, clock):
    """Reload the images module, as restarting Anki would."""

    def restart():
        importlib.reload(images)
        monkeypatch.setattr(images, "time", clock)

    return restart


@pytest.fixture
def sites(monkeypatch, api, clock, restart_images):
    restart_images()  # Also undoes the fake image search in the api fixture.
    fake = ImageSites(clock)
    monkeypatch.setattr(net, "open_url", fake.open_url)
    return fake
