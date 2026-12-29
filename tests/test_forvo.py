import io
import json
import threading
import time
import urllib.error
import urllib.parse
from datetime import datetime, timezone

import pytest
from helpers import CFG, make_note

from wordwise import fetcher, forvo, misses, net, scan, storage

ITEM = {"id": 1, "word": "Haus", "username": "Anna B", "pathmp3": "https://audio.example/haus.mp3"}


@pytest.fixture
def forvo_api(monkeypatch):
    """Fake Forvo: set state["search"] / state["mp3"] to a value, or an exception to raise."""
    state = {"search": {"attributes": {"total": 1}, "items": [ITEM]}, "mp3": b"mp3 data", "urls": []}

    def open_url(request, timeout=15):
        url = request.full_url
        state["urls"].append(url)
        response = state["search"] if "forvo.com" in url else state["mp3"]
        if isinstance(response, Exception):
            raise response
        return io.BytesIO(response if isinstance(response, bytes) else json.dumps(response).encode())

    monkeypatch.setattr(net, "open_url", open_url)
    return state


@pytest.fixture
def audio_profile(profile):
    return {**profile, "gender_field": "", "audio_field": "Audio", "audio_language": "de"}


def rejected(message="Limit/day reached."):
    return urllib.error.HTTPError("http://x", 400, "Bad Request", {}, io.BytesIO(json.dumps([message]).encode()))


def fetch(col, note, profile, key="secret", **kwargs):
    cfg = {**CFG, "forvo_api_key": key}
    return fetcher.fetch_for_note(col, note, profile, cfg, misses.Misses(), **kwargs)


def test_saves_audio_and_writes_sound_tag(col, audio_profile, forvo_api):
    note = make_note(col, Word="<b>Haus</b>")
    assert fetch(col, note, audio_profile).audio_set
    filename = note["Audio"][len("[sound:") : -1]
    assert note["Audio"] == f"[sound:{filename}]"
    assert filename.lower().startswith("wordwise_haus_forvo_annab_") and filename.endswith(".mp3")
    with open(f"{col.media.dir()}/{filename}", "rb") as f:
        assert f.read() == b"mp3 data"


def test_request_asks_for_best_rated_and_escapes_values(forvo_api):
    forvo.search_and_download("à/b c", "de", "k/1")
    url = forvo_api["urls"][0]
    assert url.startswith("https://apifree.forvo.com/key/k%2F1/format/json/action/word-pronunciations/")
    assert "/word/%C3%A0%2Fb%20c/language/de/" in url
    assert "/order/rate-desc/limit/1" in url


def test_no_pronunciation_is_reported_and_keeps_existing(col, audio_profile, forvo_api):
    forvo_api["search"] = {"attributes": {"total": 0}, "items": []}
    note = make_note(col, Word="Haus", Audio="[sound:mine.mp3]")
    result = fetch(col, note, audio_profile, overwrite=True)
    assert result.audio_not_found and not result.audio_rejected
    assert note["Audio"] == "[sound:mine.mp3]"


@pytest.mark.parametrize("reply, not_found", [({"items": []}, True), ([], False), ({"results": []}, False)])
def test_only_an_explicitly_empty_reply_means_no_pronunciation(forvo_api, reply, not_found):
    forvo_api["search"] = reply
    result = forvo.search_and_download("Haus", "de", "k")
    assert result.audio is None and result.error
    assert result.not_found == not_found


def test_rejection_shows_forvos_message_without_the_key(col, audio_profile, forvo_api):
    forvo_api["search"] = rejected()
    result = fetch(col, make_note(col, Word="Haus"), audio_profile)
    assert result.audio_rejected
    assert "Limit/day reached." in result.audio_error
    assert "secret" not in result.audio_error


@pytest.mark.parametrize("part", ["search", "mp3"])
def test_network_error_leaves_field_blank(col, audio_profile, forvo_api, part):
    forvo_api[part] = urllib.error.URLError("offline")
    note = make_note(col, Word="Haus")
    result = fetch(col, note, audio_profile)
    assert "offline" in result.audio_error and not result.audio_rejected
    assert note["Audio"] == ""


def test_makes_no_request_when_filled_disabled_or_paused(col, audio_profile, forvo_api):
    fetch(col, make_note(col, Word="Haus", Audio="[sound:mine.mp3]"), audio_profile)
    fetch(col, make_note(col, Word="Haus"), {**audio_profile, "audio_field": ""})
    paused = fetch(col, make_note(col, Word="Haus"), audio_profile, targets={fetcher.FREQUENCY})
    assert forvo_api["urls"] == []
    assert not paused.audio_not_found and paused.frequency_set


def test_missing_key_is_reported(col, audio_profile, forvo_api):
    result = fetch(col, make_note(col, Word="Haus"), audio_profile, key="")
    assert result.audio_error == "no Forvo API key configured"
    assert forvo_api["urls"] == []


@pytest.mark.parametrize("key, found", [("secret", 1), ("", 0)])
def test_scan_counts_blank_audio_only_with_a_key(col, audio_profile, key, found):
    col.add_note(make_note(col, Word="Haus", Frequency="1", Image="x"), 1)
    cfg = {"pexels_api_key": "k", "pixabay_api_key": "", "forvo_api_key": key, "profiles": [audio_profile]}
    result = scan.find_incomplete_notes(col, cfg, misses.Misses())
    assert (len(result.note_ids), result.audio_lookups) == (found, found)


def test_audio_field_is_validated(audio_profile):
    assert fetcher.field_conflict({**audio_profile, "audio_field": "Word"})
    assert fetcher.missing_fields(audio_profile, ["Word", "Frequency", "Image"]) == ["Audio"]


def at(monkeypatch, *args):
    monkeypatch.setattr(forvo, "_now", lambda: datetime(*args, tzinfo=timezone.utc))


def test_never_exceeds_300_requests_a_day(forvo_api, monkeypatch):
    at(monkeypatch, 2027, 1, 5, 12)
    results = [forvo.search_and_download("Haus", "de", "k") for _ in range(200)]
    assert len(forvo_api["urls"]) == 300  # a lookup and a download per word
    assert sum(r.audio is not None for r in results) == 150
    assert results[-1].rejected and "300" in results[-1].error
    assert forvo.requests_left() == 0


def test_does_not_start_a_word_it_cannot_download(forvo_api, monkeypatch):
    at(monkeypatch, 2027, 1, 5, 12)
    forvo_api["search"] = {"items": []}
    for _ in range(299):
        forvo.search_and_download("x", "de", "k")
    assert forvo.search_and_download("x", "de", "k").rejected
    assert len(forvo_api["urls"]) == 299


def test_failed_requests_count_too(forvo_api, monkeypatch):
    at(monkeypatch, 2027, 1, 5, 12)
    forvo_api["search"] = urllib.error.URLError("offline")
    forvo.search_and_download("Haus", "de", "k")
    assert forvo.requests_left() == 299


def test_count_resets_when_forvos_does(forvo_api, monkeypatch):
    at(monkeypatch, 2027, 1, 5, 21, 59)
    forvo.search_and_download("Haus", "de", "k")
    assert forvo.requests_left() == 298
    at(monkeypatch, 2027, 1, 5, 22, 0)
    assert forvo.requests_left() == 300


def test_damaged_usage_file_is_replaced(forvo_api):
    storage.FOLDER.mkdir()
    (storage.FOLDER / "forvo_usage.json").write_text("{broken")
    assert forvo.search_and_download("Haus", "de", "k").audio
    assert forvo.requests_left() == 298


def test_makes_no_request_if_usage_cannot_be_saved(forvo_api, monkeypatch, tmp_path):
    (tmp_path / "blocked").write_text("")
    monkeypatch.setattr(storage, "FOLDER", tmp_path / "blocked" / "user_files")
    result = forvo.search_and_download("Haus", "de", "k")
    assert result.rejected and "usage" in result.error
    assert forvo_api["urls"] == []


def test_daily_limit_holds_when_two_fetches_run_at_once(monkeypatch):
    # The daily fill can run while the WW button is used.
    monkeypatch.setattr(forvo, "DAILY_LIMIT", 10)
    requests = []

    def open_url(request, timeout=15):
        requests.append(request)
        time.sleep(0.005)
        raise urllib.error.URLError("x")

    monkeypatch.setattr(net, "open_url", open_url)
    threads = [threading.Thread(target=forvo.search_and_download, args=("Haus", "de", "key")) for _ in range(30)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert len(requests) == 9  # Each lookup keeps one request for the download.
    assert forvo.requests_left() == 1


@pytest.mark.parametrize(
    "word, language, asked",
    [
        ("der Hund", "de", "/word/Hund/language/de/"),
        ("كِتَاب", "ar", "/word/كتاب/language/ar/"),
        ("お 茶[ちゃ]", "ja", "/word/お茶/language/ja/"),
        ("casa", "pt-br", "/word/casa/language/pt/"),
    ],
)
def test_forvo_is_asked_for_the_word_as_dictionaries_list_it(col, audio_profile, forvo_api, word, language, asked):
    profile = {**audio_profile, "gender_language": language, "audio_language": language}
    fetch(col, make_note(col, Word=word), profile)
    assert asked in urllib.parse.unquote(next(url for url in forvo_api["urls"] if "forvo.com" in url))
