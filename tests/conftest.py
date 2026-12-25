"""Make wordwise's submodules importable without a running Anki GUI.

wordwise/__init__.py adds menu items to Anki's main window on import, so a bare
package stands in for it here.
"""

import io
import json
import sys
import types
from pathlib import Path

import anki.lang
import pytest
from anki.collection import Collection

_package = types.ModuleType("wordwise")
_package.__path__ = [str(Path(__file__).resolve().parent.parent / "wordwise")]
sys.modules["wordwise"] = _package

from wordwise import images, net  # noqa: E402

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
    path.write_text("haus 123\n", encoding="utf-8")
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
def api(monkeypatch):
    """Fake network: set api["response"] to a dict, or an exception to raise."""
    state = {
        "response": {"entries": [{"partOfSpeech": "noun", "senses": [{"tags": ["neuter"]}]}]},
        "urls": [],
    }

    def open_url(request, timeout=15):
        state["urls"].append(request.full_url)
        if isinstance(state["response"], Exception):
            raise state["response"]
        return io.BytesIO(json.dumps(state["response"]).encode())

    monkeypatch.setattr(net, "open_url", open_url)
    monkeypatch.setattr(images, "search_and_download", lambda *args: (b"jpeg", None))
    return state
