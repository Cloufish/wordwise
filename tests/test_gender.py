import pytest

from wordwise import gender


def noun(*tags):
    return {"partOfSpeech": "noun", "senses": [{"tags": list(tags)}]}


@pytest.mark.parametrize(
    "word, entries, expected",
    [
        ("See", [noun("masculine"), noun("feminine")], "masculine/feminine"),
        ("Band", [noun("neuter"), noun("masculine"), noun("feminine")], "neuter/masculine/feminine"),
        ("Leiter", [noun("feminine"), noun()], "feminine"),
        ("Haus", [noun("neuter", "strong"), noun("neuter")], "neuter"),
        ("Essen", [{"partOfSpeech": "name", "senses": [{"tags": ["masculine"]}]}, noun("neuter")], "neuter"),
    ],
)
def test_lists_every_gender_of_the_noun_once(api, word, entries, expected):
    api["response"] = {"entries": entries}
    assert gender.lookup(word, "de")[0] == expected


def test_noun_without_any_gender_is_reported(api):
    api["response"] = {"entries": [noun("plural"), noun()]}
    value, error, answered = gender.lookup("Leute", "de")
    assert value is None and answered
    assert "no gender" in error
