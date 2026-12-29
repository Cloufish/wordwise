import io
import json
import urllib.error

import pytest

from wordwise import net, translate


class DeepL:
    """Fake DeepL. Each reply is a translation or an HTTP status; the last one repeats."""

    def __init__(self):
        self.replies = ["The book is on the table."]
        self.requests = []

    def open_url(self, request, timeout=15):
        self.requests.append(request)
        reply = self.replies.pop(0) if len(self.replies) > 1 else self.replies[0]
        if isinstance(reply, Exception):
            raise reply
        if isinstance(reply, int):
            body = io.BytesIO(b'{"message": "Value for \'target_lang\' not supported."}')
            raise urllib.error.HTTPError(request.full_url, reply, "error", {}, body)
        return io.BytesIO(json.dumps({"translations": [{"text": reply}]}).encode())


@pytest.fixture
def deepl(monkeypatch, clock):
    fake = DeepL()
    monkeypatch.setattr(net, "open_url", fake.open_url)
    monkeypatch.setattr(translate, "time", clock)
    return fake


def run(key="secret:fx", source="de", target="en"):
    return translate.translate("Das Buch liegt auf dem Tisch.", source, target, key)


def test_translates_a_sentence(deepl):
    assert run() == translate.Translation("The book is on the table.")
    request = deepl.requests[0]
    assert request.full_url == "https://api-free.deepl.com/v2/translate"
    assert request.get_header("Authorization") == "DeepL-Auth-Key secret:fx"
    assert json.loads(request.data) == {
        "text": ["Das Buch liegt auf dem Tisch."],
        "source_lang": "DE",
        "target_lang": "EN-US",
    }


def test_paid_keys_have_their_own_address(deepl):
    run(key="secret")
    assert deepl.requests[0].full_url == "https://api.deepl.com/v2/translate"


@pytest.mark.parametrize("target, expected", [("pl", "PL"), ("en-gb", "EN-GB"), ("pt", "PT-PT"), ("pt-br", "PT-BR"), ("zh", "ZH-HANS"), ("vi", "VI")])
def test_target_language_codes(deepl, target, expected):
    run(target=target)
    assert json.loads(deepl.requests[0].data)["target_lang"] == expected


@pytest.mark.parametrize("source, expected", [("ar", "AR"), ("el", "EL"), ("zh", "ZH"), ("pt-br", "PT")])
def test_source_language_has_no_variants(deepl, source, expected):
    run(source=source)
    assert json.loads(deepl.requests[0].data)["source_lang"] == expected


@pytest.mark.parametrize("key, target, missing", [("", "en", "API key"), ("k", "", "language")])
def test_needs_a_key_and_a_language(deepl, key, target, missing):
    assert missing in run(key=key, target=target).error
    assert deepl.requests == []


@pytest.mark.parametrize("status, reason", [(403, "key"), (456, "used up"), (400, "not supported")])
def test_refusals_that_the_next_sentence_would_get_too(deepl, status, reason):
    deepl.replies = [status]
    result = run()
    assert result.refused and reason in result.error
    assert "secret" not in result.error
    assert len(deepl.requests) == 1


def test_waits_when_deepl_is_busy(deepl, clock):
    deepl.replies = [429, 529, "Done."]
    assert run().text == "Done."
    assert clock.slept >= 3


def test_gives_up_when_deepl_stays_busy(deepl, clock):
    deepl.replies = [429]
    assert run().refused
    assert len(deepl.requests) == 4
    assert clock.slept < 15


def test_other_failures_only_affect_that_sentence(deepl):
    for failure in (500, urllib.error.URLError("offline")):
        deepl.replies = [failure]
        result = run()
        assert result.error and not result.refused and not result.text
    assert net.is_network_error(result.error)
