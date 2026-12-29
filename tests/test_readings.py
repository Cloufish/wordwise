import pytest

from wordwise import readings


# As Wiktionary writes them, next to the pinyin on the same page.
@pytest.mark.parametrize(
    "ipa, expected",
    [
        ("/ɕy̯ɛ³⁵ ɕi³⁵/", "xuéxí"),
        ("/tʰoʊ̯³⁵ fä³/", "tóufa"),
        ("/lɑʊ̯²¹⁴⁻²¹ ʂɻ̩⁵⁵/", "lǎoshī"),
        ("/ʂən³⁵ mə³/", "shénme"),
        ("/sɹ̩⁵¹/", "sì"),
        ("/ɻ̩⁵¹ pən²¹⁴⁻²¹⁽⁴⁾/", "rìběn"),
        ("/pʰiŋ³⁵ ku̯ɔ²¹⁴⁻²¹⁽⁴⁾/", "píngguǒ"),
        ("/ly⁵¹⁻⁵³ sɤ⁵¹/", "lǜsè"),
        ("/ˀɤɻ⁵¹/", "èr"),
        ("/fu̯ɔ³⁵/", "fó"),
        ("/u̯ɔ²¹⁴/", "wǒ"),
        # Syllables that start with a vowel are set apart.
        ("/ny²¹⁴⁻²¹ ˀɤɻ³⁵/", "nǚ'ér"),
        ("/ɕi⁵⁵ ˀän⁵⁵/", "xī'ān"),
        # The dictionary tone, not the one it changes to here
        ("/pu⁵¹⁻³⁵ kʰɤ⁵¹ t͡ɕʰi¹/", "bùkèqi"),
        # Cantonese, and nothing at all
        ("/hɔːk̚² t͡saːp̚²/", ""),
        ("", ""),
    ],
)
def test_pinyin(ipa, expected):
    assert readings.pinyin(ipa) == expected


@pytest.mark.parametrize(
    "kana, romaji, same",
    [
        ("がっこう", "gakkō", True),
        ("こおり", "kōri", True),
        ("きょう", "kyō", True),
        ("まっちゃ", "matcha", True),
        ("ほんや", "hon'ya", True),
        ("はなぢ", "hanaji", True),
        ("おねえさん", "onēsan", True),
        ("テーブル", "tēburu", True),
        ("じゅうどう", "jūdō", True),
        ("みず", "mizu", True),
        ("すい", "mizu", False),
        ("こんにち", "kyō", False),
        ("か", "kana", False),
    ],
)
def test_kana_and_romaji_that_are_read_the_same(kana, romaji, same):
    assert readings.is_same(kana, romaji) == same
