import pytest
from helpers import REPLIES

from wordwise import dictionary, forms


def find(api, key, types=(), meaning=""):
    api["response"] = REPLIES[key]
    language, word = key.split("/")
    return forms.find(dictionary.look_up(word, language), set(types), meaning)


@pytest.mark.parametrize(
    "key, expected",
    [
        ("de/gehen", ["geht", "ging", "ist gegangen"]),
        ("de/denken", ["denkt", "dachte", "gedacht"]),
        ("de/fahren", ["fährt", "fuhr", "hat/ist gefahren"]),
        ("fr/prendre", ["prends", "pris", "prendrai"]),
        ("fr/aller", ["vais", "est allé", "irai"]),
        ("fr/être", ["suis", "été", "serai"]),
        ("fr/appeler", ["appelle", "appelé", "appellerai"]),
        ("fr/falloir", ["faut", "fallu", "faudra"]),
        ("es/tener", ["tengo", "tuve", "tenido"]),
        ("en/go", ["went", "gone"]),
        ("en/be", ["was", "been"]),
        # Wiktionary marks the stress (vàdo), which Italians don't write.
        ("it/andare", ["vado", "è andato", "andai"]),
        ("it/essere", ["sono", "è stato", "fui"]),
        ("it/vedere", ["vedo", "visto", "vidi"]),
        ("pt/fazer", ["faço", "fiz", "feito"]),
        ("nl/gaan", ["gaat", "ging", "gegaan"]),
        ("nl/kopen", ["koopt", "kocht", "gekocht"]),
        ("nl/lachen", ["lacht", "lachte", "gelachen"]),
        ("nl/willen", ["wil", "wilde", "gewild"]),
        ("ko/춥다", ["추워요", "추웠어요", "추우니"]),
        ("ko/듣다", ["들어요", "들었어요", "들으니"]),
        # These can't be told from the dictionary form, so they always count.
        ("pl/iść", ["idę", "idzie", "szedł"]),
        ("pl/mówić", ["mówię", "mówi", "mówił"]),
        ("pl/zrobić", ["zrobię", "zrobi", "zrobił"]),
        ("pl/być", ["jestem", "jest", "był"]),
        ("el/γράφω", ["έγραψα", "θα γράψω"]),
        ("el/έρχομαι", ["ήρθα", "θα έρθω"]),
        ("el/είμαι", ["ήμουν"]),
        ("ar/كتب", ["يَكْتُبُ", "كِتَابَة"]),
        ("ja/食べる", ["食べます", "食べて", "食べない"]),
    ],
)
def test_key_forms_of_irregular_verbs(api, key, expected):
    assert find(api, key).forms == expected


@pytest.mark.parametrize(
    "key, expected",
    [
        ("de/Haus", ["Häuser"]),
        ("de/Hund", ["Hunde"]),
        ("de/Herz", ["Herzen"]),
        ("fr/cheval", ["chevaux"]),
        ("en/mouse", ["mice"]),
        ("en/child", ["children"]),
        ("es/luz", ["luces"]),
        ("it/uomo", ["uomini"]),
        ("it/dito", ["dita"]),
        ("pt/mão", ["mãos"]),
        ("pt/coração", ["corações"]),
        ("nl/huis", ["huizen"]),
        ("nl/stad", ["steden"]),
        ("pl/człowiek", ["ludzie"]),
        ("pl/ręka", ["ręce"]),
        ("el/πόλη", ["πόλεις"]),
        ("ar/كتاب", ["كُتُب"]),
        # Both are in use.
        ("ar/مدرسة", ["مَدْرَسَات", "مَدَارِس"]),
    ],
)
def test_plurals(api, key, expected):
    assert find(api, key).forms == expected


@pytest.mark.parametrize(
    "key, expected",
    [
        ("de/gut", ["besser", "am besten"]),
        ("de/gern", ["lieber", "am liebsten"]),
        ("fr/beau", ["belle", "beaux", "bel"]),
        ("fr/heureux", ["heureuse"]),
        ("fr/petit", ["moindre"]),
        ("en/good", ["better", "best"]),
        ("it/bene", ["meglio"]),
        ("pt/bom", ["boa", "melhor"]),
        ("pt/pequeno", ["menor"]),
        ("nl/goed", ["beter", "best"]),
        ("pl/dobry", ["lepszy"]),
        ("pl/dobrze", ["lepiej"]),
        ("el/μεγάλος", ["μεγαλύτερος"]),
        ("ar/كبير", ["كِبَار", "أَكْبَر"]),
        ("ja/いい", ["よくて"]),
    ],
)
def test_irregular_forms_of_adjectives_and_adverbs(api, key, expected):
    assert find(api, key).forms == expected


@pytest.mark.parametrize(
    "key",
    [
        "de/machen", "de/schön", "fr/parler", "fr/finir", "fr/vendre", "fr/phare", "fr/livre", "es/hablar", "en/walk",
        "it/parlare", "it/finire", "it/alzarsi", "it/amico", "it/città", "it/cattivo", "it/grande",
        "pt/falar", "pt/homem", "pt/animal", "pt/português", "nl/werken", "nl/groot", "nl/lief", "el/καλός",
        "ja/高い", "ja/綺麗", "ja/学校", "ja/勉強", "ko/먹다", "ko/학교", "zh/學習", "vi/mèo",
    ],
)  # fmt: skip
def test_regular_words_have_no_irregular_forms_for_good(api, key):
    found = find(api, key)
    assert found.forms == []
    assert found.is_regular
    assert "regular" in found.error


def test_word_type_in_the_definition_picks_the_entry(api):
    # As a noun, "to mouse" is irregular. As a verb it isn't.
    assert find(api, "en/mouse", {"verb"}).is_regular
    assert find(api, "en/mouse", {"noun"}).forms == ["mice"]


def test_meaning_in_the_definition_picks_the_entry(api):
    assert find(api, "fr/devoir", meaning="duty").is_regular
    assert find(api, "fr/devoir", meaning="to have to, must").forms == ["dois", "dû", "devrai"]


@pytest.mark.parametrize("word, past", [("hear", "heard"), ("put", "put")])
def test_english_verbs_that_only_look_regular(api, word, past):
    listed = [{"word": past, "tags": ["past"]}, {"word": past, "tags": ["participle", "past"]}]
    api["response"] = {"entries": [{"partOfSpeech": "verb", "forms": listed}]}
    assert forms.find(dictionary.look_up(word, "en"), set(), "").forms == [past, past]


def test_word_the_dictionary_lists_no_forms_for(api):
    api["response"] = {"entries": [{"partOfSpeech": "verb", "senses": []}]}
    found = forms.find(dictionary.look_up("haus", "de"), set(), "")
    assert found.forms == [] and found.error and not found.is_regular


def test_languages_without_rules_are_named(api):
    found = forms.find(dictionary.look_up("hus", "sv"), set(), "")
    assert found.forms == [] and not found.is_regular
    assert "sv" in found.error and "ar, de, el, en, es, fr, it, ja, ko, nl, pl, pt" in found.error


def test_brazilian_portuguese_has_the_same_rules(api):
    api["response"] = REPLIES["pt/fazer"]
    assert forms.find(dictionary.look_up("fazer", "pt-br"), set(), "").forms == ["faço", "fiz", "feito"]
