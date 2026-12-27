import json

import pytest

from wordwise import frequency


@pytest.fixture
def word_list(tmp_path):
    def write(content, encoding="utf-8", name="list.txt"):
        path = tmp_path / name
        path.write_bytes(content.encode(encoding))
        return str(path)

    return write


@pytest.fixture
def json_list(word_list):
    def write(content, encoding="utf-8", name="list.json"):
        return word_list(json.dumps(content, ensure_ascii=False), encoding, name)

    return write


def test_gives_the_rank_in_the_list(word_list):
    path = word_list("ich 5890279\nsie 3806767\nhaus 70976\n")
    assert frequency.lookup("ich", path) == "1"
    assert frequency.lookup("Haus", path) == "3"
    assert frequency.lookup("Baum", path) is None


def test_word_listed_twice_keeps_its_best_rank(word_list):
    assert frequency.lookup("haus", word_list("haus 9\nund 8\nHaus 7\n")) == "1"


def test_unusable_lines_do_not_count(word_list):
    assert frequency.lookup("haus", word_list("\nich 5\n\nbroken\nhaus 1\n")) == "2"


def test_list_in_another_encoding_finds_nothing_instead_of_crashing(word_list):
    assert frequency.lookup("haus", word_list("für 10\nhaus 5\n", "latin-1")) is None


def test_json_list_gives_the_position_of_the_word(json_list):
    path = json_list(["ist", "nicht", "schön"])
    assert frequency.lookup("ist", path) == "1"
    assert frequency.lookup(" schön ", path) == "3"
    assert frequency.lookup("Baum", path) is None


def test_json_list_is_recognised_whatever_the_case_of_its_extension(json_list):
    assert frequency.lookup("nicht", json_list(["ist", "nicht"], name="LIST.JSON")) == "2"


def test_same_spelling_wins_over_a_more_common_one_with_other_capitals(json_list):
    path = json_list(["weg", "und", "Weg"])
    assert frequency.lookup("weg", path) == "1"
    assert frequency.lookup("Weg", path) == "3"


def test_other_capitals_are_used_when_the_spelling_is_not_listed(json_list):
    path = json_list(["und", "Haus", "HAUS"])
    assert frequency.lookup("haus", path) == "2"


def test_json_list_saved_with_a_byte_order_mark_works(json_list):
    assert frequency.lookup("ich", json_list(["ich", "ist"], "utf-8-sig")) == "1"


def test_entries_that_are_not_words_keep_the_ranks_of_the_others(json_list):
    assert frequency.lookup("haus", json_list(["ich", None, 5, "haus"])) == "4"


@pytest.mark.parametrize("content", ['["ich", "ist"', "", '{"ich": 1}', '"ich"', "5", '[["ich", 1]]'])
def test_unusable_json_finds_nothing_instead_of_crashing(word_list, content):
    assert frequency.lookup("ich", word_list(content, name="list.json")) is None
