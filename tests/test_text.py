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
        ("il libro", "it", "libro"),
        ("l'uomo", "it", "uomo"),
        ("un'amica", "it", "amica"),
        ("gli uomini", "it", "uomini"),
        ("bello, -a", "it", "bello"),
        ("o livro", "pt", "livro"),
        ("uma casa", "pt-br", "casa"),
        ("het huis", "nl", "huis"),
        ("zich wassen", "nl", "wassen"),
        ("ο άνθρωπος", "el", "άνθρωπος"),
        ("η πόλη", "el", "πόλη"),
        ("Το σπίτι", "el", "σπίτι"),
        ("καλός -ή -ό", "el", "καλός"),
        ("uczyć się", "pl", "uczyć"),
        # Vowel marks and the filler line are left out: dictionaries list the bare letters.
        ("كَتَبَ", "ar", "كتب"),
        ("كـتاب", "ar", "كتاب"),
        ("مدرسة، مدارس", "ar", "مدرسة"),
        # Readings next to the word, also in Anki's furigana notation
        ("食べる[たべる]", "ja", "食べる"),
        ("食べる【たべる】", "ja", "食べる"),
        ("お 茶[ちゃ]", "ja", "お茶"),
        ("学校（がっこう）", "ja", "学校"),
        ("学习（xuéxí）", "zh", "学习"),
        ("学习／學習", "zh", "学习"),
        ("漂亮、美丽", "zh", "漂亮"),
        ("학교(學校)", "ko", "학교"),
        ("trường học", "vi", "trường học"),
        # Not articles here:
        ("die", "de", "die"),
        ("die hard", "en", "die hard"),
        ("auf jeden Fall", "de", "auf jeden Fall"),
        ("aujourd'hui", "fr", "aujourd'hui"),
        ("a partir de", "pt", "a partir de"),
        ("o", "pt", "o"),
        ("się", "pl", "się"),
        ("peut-être", "fr", "peut-être"),
        ("20:00", "ja", "20:00"),
        ("un arbre", "xx", "un arbre"),
        ("(…)", "de", "(…)"),
    ],
)
def test_headword_is_what_a_dictionary_lists(word, language, expected):
    assert text.headword(word, language) == expected


@pytest.mark.parametrize(
    "word, language, expected",
    [
        ("الكتاب", "ar", "كتاب"),
        ("con mèo", "vi", "mèo"),
        ("勉強する", "ja", "勉強"),
        ("静かな", "ja", "静か"),
        ("levantar-se", "pt", "levantar"),
        ("Haus", "de", ""),
        ("する", "ja", ""),
        ("con", "vi", ""),
    ],
)
def test_shorter_spelling_to_try_if_a_word_is_not_listed(word, language, expected):
    assert text.shorter(word, language) == expected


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
