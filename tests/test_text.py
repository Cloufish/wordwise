import pytest

from wordwise import text


@pytest.mark.parametrize(
    "word, language, expected",
    [
        ("Hund", "de", "Hund"),
        ("der Hund", "de", "Hund"),
        ("eine Katze", "de", "Katze"),
        ("sich freuen", "de", "freuen"),
        ("(sich) freuen", "de", "freuen"),
        ("un arbre", "fr", "arbre"),
        ("l'arbre", "fr", "arbre"),
        ("l’arbre", "fr", "arbre"),
        ("s'appeler", "fr", "appeler"),
        ("beau, belle", "fr", "beau"),
        ("beau/belle", "fr", "beau"),
        ("to go", "en", "go"),
        ("el agua", "es", "agua"),
        # Not articles here:
        ("die", "de", "die"),
        ("die hard", "en", "die hard"),
        ("auf jeden Fall", "de", "auf jeden Fall"),
        ("aujourd'hui", "fr", "aujourd'hui"),
        ("un arbre", "xx", "un arbre"),
        ("(…)", "de", "(…)"),
    ],
)
def test_headword_is_what_a_dictionary_lists(word, language, expected):
    assert text.headword(word, language) == expected


@pytest.mark.parametrize(
    "definition, expected",
    [
        ("(n.) lighthouse", {"noun"}),
        ("(v.) to take", {"verb"}),
        ("(n. f.) flower", {"noun"}),
        ("(noun, feminine) flower", {"noun"}),
        ("[adj.] beautiful", {"adjective"}),
        ("v. to take", {"verb"}),
        ("<i>Noun</i> <br>1. house; building", {"noun"}),
        ("Proper noun<br>1. Essen", {"noun"}),
        ("Verb<br>1. to eat<br>Noun<br>1. food", {"verb", "noun"}),
        # Local dictionaries don't all give the word type.
        ("house, building", set()),
        ("(countable) house", set()),
        ("(particle physics) a quark", set()),
        ("phrase book", set()),
        ("", set()),
    ],
)
def test_word_types_named_in_a_definition(definition, expected):
    assert text.word_types(definition) == expected


def test_sentence_without_formatting_or_sound():
    assert text.sentence("Das <b>Buch</b> liegt&nbsp;hier.[sound:a.mp3]<br>") == "Das Buch liegt hier."
