import threading
import time
import urllib.error
from urllib.parse import parse_qs, urlsplit

import pytest

from wordwise import images, storage

NOTHING_PEXELS, NOTHING_PIXABAY = {"photos": []}, {"hits": []}
OFFLINE = urllib.error.URLError("offline")


def search(query="house", pexels="key", pixabay="key"):
    return images.search_and_download(query, pexels, pixabay)


def use_up_the_hour(sites):
    for _ in range(images.PEXELS_HOURLY_LIMIT):
        assert search().data
    assert images.pexels_wait() > 0


def test_small_batch_takes_seconds_not_minutes(sites, clock):
    assert all(search().data for _ in range(10))
    assert clock.slept <= 10


def test_searches_are_at_least_a_second_apart(sites):
    for _ in range(5):
        search()
    times = [t for t, _ in sites.pexels_searches]
    assert all(later - earlier >= 1 for earlier, later in zip(times, times[1:]))


def test_stays_below_pexels_limit_of_200_an_hour(sites, clock):
    for _ in range(400):
        clock.sleep(images.pexels_wait())
        assert search(pixabay="").data
    assert sites.most_pexels_searches_in_an_hour() == images.PEXELS_HOURLY_LIMIT == 180


def test_limit_survives_restarting_anki(sites, restart_images):
    use_up_the_hour(sites)
    restart_images()
    search(pixabay="")
    assert len(sites.pexels_searches) == images.PEXELS_HOURLY_LIMIT


def test_limit_holds_even_if_the_count_cannot_be_saved(sites, monkeypatch, tmp_path):
    (tmp_path / "blocked").write_text("")
    monkeypatch.setattr(storage, "FOLDER", tmp_path / "blocked" / "user_files")
    use_up_the_hour(sites)
    search(pixabay="")
    assert len(sites.pexels_searches) == images.PEXELS_HOURLY_LIMIT


def test_single_search_at_the_limit_uses_pixabay_without_waiting(sites, clock):
    use_up_the_hour(sites)
    slept = clock.slept
    assert b"pixabay" in search().data
    assert clock.slept - slept <= 1
    assert len(sites.pexels_searches) == images.PEXELS_HOURLY_LIMIT


def test_search_at_the_limit_says_when_to_try_again(sites, clock):
    use_up_the_hour(sites)
    result = search(pixabay="")
    assert "in 58 min" in result.error  # The first of the 180 was 179 seconds ago; rounded up.
    assert not result.not_found and not result.refused_by


def test_wait_for_a_whole_batch(sites, clock):
    assert images.pexels_wait(180) == 0
    assert images.pexels_wait(181) == 3600
    for _ in range(100):
        search()
    clock.now = sites.pexels_searches[-1][0] + 600
    assert images.pexels_wait(80) == 0
    assert 2900 <= images.pexels_wait(81) <= 3000  # When the first of the 100 is an hour old.
    assert images.pexels_wait(181) == 3600  # When the first of these is.


@pytest.mark.parametrize(
    "pexels, pixabay, pixabay_key, not_found",
    [
        (NOTHING_PEXELS, NOTHING_PIXABAY, "key", True),
        (NOTHING_PEXELS, None, "", True),
        (NOTHING_PEXELS, OFFLINE, "key", False),
        (OFFLINE, NOTHING_PIXABAY, "key", False),
        (500, NOTHING_PIXABAY, "key", False),
    ],
)
def test_not_found_needs_an_answer_from_every_provider(sites, pexels, pixabay, pixabay_key, not_found):
    sites.pexels, sites.pixabay = pexels, pixabay
    result = search(pixabay=pixabay_key)
    assert result.data is None and result.error
    assert result.not_found == not_found


def test_nothing_is_missing_when_no_provider_was_asked(sites):
    assert not search(pexels="", pixabay="").not_found


@pytest.mark.parametrize("status, refused", [(401, True), (403, True), (429, True), (500, False)])
def test_tells_which_provider_refused(sites, status, refused):
    sites.pexels, sites.pixabay = status, NOTHING_PIXABAY
    assert ("pexels" in search().refused_by) == refused
    sites.pexels, sites.pixabay = NOTHING_PEXELS, status
    assert ("pixabay" in search().refused_by) == refused


@pytest.mark.parametrize(
    "language, locale, lang",
    [
        ("de", "de-DE", "de"),
        ("ja", "ja-JP", "ja"),
        ("zh", "zh-CN", "zh"),
        ("pt", "pt-BR", "pt"),
        ("pt-br", "pt-BR", "pt"),
        ("el", "el-GR", "el"),
        ("vi", "vi-VN", "vi"),
        # Neither site can search in Arabic, nor in languages Wordwise doesn't know.
        ("ar", None, None),
        ("xx", None, None),
        ("", None, None),
    ],
)
def test_sites_are_told_the_language_of_the_search(sites, language, locale, lang):
    sites.pexels = NOTHING_PEXELS
    images.search_and_download("word", "key", "key", language)
    [(_, pexels)], [(_, pixabay)] = sites.pexels_searches, sites.pixabay_searches
    assert parse_qs(urlsplit(pexels).query).get("locale", [None]) == [locale]
    assert parse_qs(urlsplit(pixabay).query).get("lang", [None]) == [lang]


@pytest.mark.parametrize("query, sent", [("word " * 40, "word " * 19 + "word"), ("長" * 150, "長" * 100)])
def test_query_is_kept_within_pixabays_100_characters(sites, query, sent):
    sites.pexels = NOTHING_PEXELS
    search(query)
    assert parse_qs(urlsplit(sites.pexels_searches[0][1]).query)["query"] == [sent]
    assert parse_qs(urlsplit(sites.pixabay_searches[0][1]).query)["q"] == [sent]


def test_limit_holds_when_two_fetches_run_at_once(sites, monkeypatch):
    # The daily fill can run while the WW button is used.
    monkeypatch.setattr(images._pexels_limit, "_limit", 10)
    threads = [threading.Thread(target=search, kwargs={"pixabay": ""}) for _ in range(40)]
    monkeypatch.setattr(images._pexels_rate_limiter, "wait", lambda: time.sleep(0.005))
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert len(sites.pexels_searches) == 10
