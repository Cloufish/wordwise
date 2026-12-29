import pytest
from helpers import CFG, make_note

from wordwise import fetcher, images, misses, text

# What VocabSieve writes: from Wiktionary, and from an imported dictionary dump.
VOCABSIEVE_WIKTIONARY = "Noun<br>1. house, building<br>2. home, household<br>Proper noun<br>1. a surname"
VOCABSIEVE_DICTIONARY = (
    "<i>Noun</i> <br>\n<strong>Haus n (strong, genitive Hauses, plural Häuser)</strong><br>\n"
    " /haʊ̯s/  [Standard]<br>\n1. (countable) house<br>\n2. home"
)


@pytest.mark.parametrize(
    "definition, meaning",
    [
        ("house", "house"),
        ("house<br>building", "house"),
        ("<div>house</div><div>building</div>", "house"),
        ("<ol><li>house</li><li>home</li></ol>", "house"),
        ("<br>&nbsp;<br><b>house</b>", "house"),
        (VOCABSIEVE_WIKTIONARY, "house, building"),
        (VOCABSIEVE_DICTIONARY, "house"),
        ("<i>noun</i><br>house", "house"),
        ("article", "article"),
        ("[1] house<br>[2] home", "house"),
        ("1. (archaic)<br>2. to lock; to close", "to lock"),
        ("(transitive, informal) to lock", "to lock"),
        ("lock (device for fastening)", "lock (device for fastening)"),
        ("a well-known person", "a well-known person"),
        ("a small, furry animal", "a small, furry animal"),
        ("1.5 litre bottle", "1.5 litre bottle"),
        ("", ""),
        ("<br>", ""),
    ],
)
def test_first_meaning(definition, meaning):
    assert text.first_meaning(definition) == meaning


def searched(col, profile, monkeypatch, **values):
    queries = []
    search = images.search_and_download
    monkeypatch.setattr(images, "search_and_download", lambda query, *keys: queries.append(query) or search(query, *keys))
    fetcher.fetch_for_note(col, make_note(col, **values), profile, CFG, misses.Misses())
    return queries


def test_images_are_searched_by_the_first_meaning(col, profile, monkeypatch):
    profile["image_search_field"] = "Definition"
    assert searched(col, profile, monkeypatch, Word="Haus", Definition=VOCABSIEVE_WIKTIONARY) == ["house, building"]


def test_images_are_searched_by_the_word_without_a_definition(col, profile, monkeypatch):
    profile["image_search_field"] = "Definition"
    assert searched(col, profile, monkeypatch, Word="Haus", Definition="<br>") == ["Haus"]


def test_sites_are_told_the_language_only_when_the_word_is_searched(col, profile, monkeypatch):
    profile["image_search_field"] = "Definition"
    asked = []
    monkeypatch.setattr(images, "search_and_download", lambda *args: asked.append(args) or images.ImageResult())
    for definition in ("house", ""):
        note = make_note(col, Word="Haus", Definition=definition)
        fetcher.fetch_for_note(col, note, profile, CFG, misses.Misses())
    assert [(query, language) for query, _, _, language in asked] == [("house", ""), ("Haus", "de")]


def test_lines_in_the_word_field_are_not_glued_together():
    assert text.plain_text("das<br>Haus") == "das Haus"
