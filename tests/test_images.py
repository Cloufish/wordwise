import threading
import time
import urllib.error
from urllib.parse import parse_qs, urlsplit

import pytest
from helpers import WRONG_PIXABAY_KEY, most_in_an_hour

from wordwise import images, storage

NOTHING_PEXELS, NOTHING_PIXABAY = {"photos": []}, {"hits": []}
OFFLINE = urllib.error.URLError("offline")
BOTH = {"pexels_api_key": "key", "pixabay_api_key": "key"}
ONLY_PIXABAY = {"pexels_api_key": "", "pixabay_api_key": "key"}
ONLY_PEXELS = {"pexels_api_key": "key", "pixabay_api_key": ""}
NO_KEYS = {"pexels_api_key": "", "pixabay_api_key": ""}


def search(query="house", pexels="key", pixabay="key"):
    return images.search_and_download(query, pexels, pixabay)


def use_up_the_hour(sites):
    for _ in range(images.HOURLY_LIMIT):
        assert search().data
    assert images.wait(ONLY_PEXELS) > 0


def test_small_batch_takes_seconds_not_minutes(sites, clock):
    assert all(search().data for _ in range(10))
    assert clock.slept <= 10


def test_searches_are_at_least_a_second_apart(sites):
    for _ in range(5):
        search()
    times = [t for t, _ in sites.pexels_searches]
    assert all(later - earlier >= 1 for earlier, later in zip(times, times[1:]))


@pytest.mark.parametrize("site, cfg", [("pexels", ONLY_PEXELS), ("pixabay", ONLY_PIXABAY)])
def test_stays_below_180_searches_an_hour_on_each_site(sites, clock, site, cfg):
    for _ in range(400):
        clock.sleep(images.wait(cfg))
        assert images.search_and_download("house", *cfg.values()).data
    searches = getattr(sites, f"{site}_searches")
    assert len(searches) == 400
    assert most_in_an_hour(searches) == images.HOURLY_LIMIT == 180


@pytest.mark.parametrize("site, cfg", [("pexels", ONLY_PEXELS), ("pixabay", ONLY_PIXABAY)])
def test_limit_survives_restarting_anki(sites, restart_images, site, cfg):
    for _ in range(images.HOURLY_LIMIT):
        assert images.search_and_download("house", *cfg.values()).data
    restart_images()
    assert not images.search_and_download("house", *cfg.values()).data
    assert len(getattr(sites, f"{site}_searches")) == images.HOURLY_LIMIT


def test_each_site_has_its_own_count(sites):
    use_up_the_hour(sites)
    assert images.wait(ONLY_PEXELS) > 0
    assert images.wait(ONLY_PIXABAY) == 0


def test_waits_for_the_site_that_is_asked_first(sites):
    use_up_the_hour(sites)
    assert images.wait(BOTH) == images.wait(ONLY_PEXELS)
    assert images.wait(NO_KEYS, 1000) == 0


@pytest.mark.parametrize("cfg, first", [(BOTH, "pexels"), (ONLY_PEXELS, "pexels"), (ONLY_PIXABAY, "pixabay"), (NO_KEYS, "")])
def test_pexels_is_asked_first_if_it_has_a_key(cfg, first):
    assert images.first_site(cfg) == first


def test_limit_holds_even_if_the_count_cannot_be_saved(sites, monkeypatch, tmp_path):
    (tmp_path / "blocked").write_text("")
    monkeypatch.setattr(storage, "FOLDER", tmp_path / "blocked" / "user_files")
    use_up_the_hour(sites)
    search(pixabay="")
    assert len(sites.pexels_searches) == images.HOURLY_LIMIT


def test_single_search_at_the_limit_uses_pixabay_without_waiting(sites, clock):
    use_up_the_hour(sites)
    slept = clock.slept
    assert b"pixabay" in search().data
    assert clock.slept - slept <= 1
    assert len(sites.pexels_searches) == images.HOURLY_LIMIT


def test_search_at_the_limit_says_when_to_try_again(sites, clock):
    use_up_the_hour(sites)
    result = search(pixabay="")
    assert "in 58 min" in result.error  # The first of the 180 was 179 seconds ago; rounded up.
    assert not result.not_found and not result.refused_by


def test_wait_for_a_whole_batch(sites, clock):
    assert images.wait(BOTH, 180) == 0
    assert images.wait(BOTH, 181) == 3600
    for _ in range(100):
        search()
    clock.now = sites.pexels_searches[-1][0] + 600
    assert images.wait(BOTH, 80) == 0
    assert 2900 <= images.wait(BOTH, 81) <= 3000  # When the first of the 100 is an hour old.
    assert images.wait(BOTH, 181) == 3600  # When the first of these is.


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


def test_pixabay_refuses_a_wrong_key_with_status_400(sites):
    sites.pixabay = WRONG_PIXABAY_KEY
    result = search(pexels="")
    assert result.refused_by == ["pixabay"] and not result.not_found
    assert "Invalid or missing API key" in result.error


def test_other_bad_requests_do_not_mean_that_the_key_is_refused(sites):
    sites.pixabay = (400, '[ERROR 400] "q" is out of valid range.')
    assert search(pexels="").refused_by == []


def test_error_only_names_sites_that_have_a_key(sites):
    sites.pexels, sites.pixabay = NOTHING_PEXELS, NOTHING_PIXABAY
    assert "Pexels" not in search(pexels="").error
    assert "Pixabay" not in search(pixabay="").error
    assert "Pexels" in search().error and "Pixabay" in search().error
    assert search(pexels="", pixabay="").error == "no Pexels or Pixabay API key configured"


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


@pytest.mark.parametrize("site, cfg", [("pexels", ONLY_PEXELS), ("pixabay", ONLY_PIXABAY)])
def test_limit_holds_when_two_fetches_run_at_once(sites, monkeypatch, site, cfg):
    # The daily fill can run while the WW button is used.
    monkeypatch.setattr(images._sites[site].limit, "_limit", 10)
    monkeypatch.setattr(images._sites[site].rate_limiter, "wait", lambda: time.sleep(0.005))
    threads = [threading.Thread(target=images.search_and_download, args=("house", *cfg.values())) for _ in range(40)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert len(getattr(sites, f"{site}_searches")) == 10
