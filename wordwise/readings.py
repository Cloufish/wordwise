"""How to read a word whose spelling doesn't show it: pinyin, and kana.

The dictionary's Mandarin transcriptions are generated from pinyin, so they can be turned
back into it. For Japanese it only has romaji, which helps to pick the right kana.
"""

from __future__ import annotations

import re
import unicodedata

# Transcriptions without tie bars, rings and other marks -> pinyin.
_INITIALS = {
    "pʰ": "p", "p": "b", "b": "b", "m": "m", "f": "f",
    "tʰ": "t", "t": "d", "d": "d", "n": "n", "l": "l",
    "kʰ": "k", "k": "g", "g": "g", "x": "h",
    "tɕʰ": "q", "tɕ": "j", "dʑ": "j", "ɕ": "x",
    "ʈʂʰ": "ch", "ʈʂ": "zh", "ɖʐ": "zh", "ʂ": "sh", "ɻ": "r",
    "tsʰ": "c", "ts": "z", "dz": "z", "s": "s",
    "": "",
}  # fmt: skip
_FINALS = {
    "a": "a", "ɔ": "o", "ɤ": "e", "ə": "e", "aɪ": "ai", "eɪ": "ei", "ɑʊ": "ao", "oʊ": "ou",
    "an": "an", "ən": "en", "ɑŋ": "ang", "ɤŋ": "eng", "ʊŋ": "ong", "ɤɻ": "er", "ɻ": "i", "ɹ": "i",
    "i": "i", "ia": "ia", "iɛ": "ie", "iɑʊ": "iao", "ioʊ": "iu", "iɛn": "ian", "in": "in", "iɑŋ": "iang",
    "iŋ": "ing", "iʊŋ": "iong", "u": "u", "ua": "ua", "uɔ": "uo", "uaɪ": "uai", "ueɪ": "ui", "uan": "uan",
    "uən": "un", "uɑŋ": "uang", "uəŋ": "ueng", "y": "ü", "yɛ": "üe", "yɛn": "üan", "yn": "ün",
}  # fmt: skip
# How syllables without an initial are spelled.
_ALONE = {
    "i": "yi", "in": "yin", "ing": "ying", "iu": "you", "u": "wu", "ui": "wei", "un": "wen", "ueng": "weng",
    "ü": "yu", "üe": "yue", "üan": "yuan", "ün": "yun",
}  # fmt: skip
_TONES = {"⁵⁵": "\u0304", "³⁵": "\u0301", "²¹⁴": "\u030c", "⁵¹": "\u0300"}
_SYLLABLE = re.compile(
    rf"({'|'.join(sorted(_INITIALS, key=len, reverse=True))})({'|'.join(sorted(_FINALS, key=len, reverse=True))})"
    r"([¹²³⁴⁵]*)(?:⁻.*)?"
)


def pinyin(ipa: str) -> str:
    """The pinyin of a Mandarin transcription; empty if any syllable isn't clear."""
    # The marks removed: tie bar, "not a syllable", voiceless, syllabic, centralized.
    bare = re.sub("[\u0361\u032f\u0325\u030a\u0329\u0308ˀ/\\[\\]]", "", unicodedata.normalize("NFD", ipa))
    syllables = [_syllable(part.translate({ord("j"): "i", ord("w"): "u", ord("ɥ"): "y"})) for part in bare.split()]
    if not all(syllables):
        return ""
    # Without the apostrophe, xī'ān would be read as xiān.
    joined = "".join("'" + s if i and unicodedata.normalize("NFD", s)[0] in "aeo" else s for i, s in enumerate(syllables))
    return unicodedata.normalize("NFC", joined)


def _syllable(ipa: str) -> str:
    match = _SYLLABLE.fullmatch(ipa)
    if not match:
        return ""
    initial, final, tone = _INITIALS[match[1]], _FINALS[match[2]], match[3]
    if match[2] == "ɻ" and not initial:
        initial = "r"  # rì, which is only written with one ɻ
    if not initial:
        final = _ALONE.get(final) or re.sub("^i", "y", re.sub("^u", "w", final))
    elif initial in ("j", "q", "x"):
        final = final.replace("ü", "u")
    elif initial in ("b", "p", "m", "f") and final == "uo":
        final = "o"
    if tone not in _TONES:
        return initial + final
    # The tone mark goes on a or e, on the o of ou, or else on the last vowel.
    place = (re.search("[ae]|o(?=u)", final) or re.search("[iouü](?=[^iouü]*$)", final)).end()
    return initial + final[:place] + _TONES[tone] + final[place:]


_ROWS = {
    "": "あいうえお", "k": "かきくけこ", "s": "さしすせそ", "t": "たちつてと", "n": "なにぬねの", "h": "はひふへほ",
    "m": "まみむめも", "r": "らりるれろ", "g": "がぎぐげご", "z": "ざじずぜぞ", "d": "だぢづでど", "b": "ばびぶべぼ",
    "p": "ぱぴぷぺぽ",
}  # fmt: skip
_ROMAJI = {
    **{kana: row + vowel for row, kanas in _ROWS.items() for kana, vowel in zip(kanas, "aiueo")},
    "し": "shi", "ち": "chi", "つ": "tsu", "ふ": "fu", "じ": "ji", "ぢ": "ji", "づ": "zu",
    "や": "ya", "ゆ": "yu", "よ": "yo", "わ": "wa", "を": "o", "ん": "n", "ー": "",
}  # fmt: skip


def _romaji(kana: str) -> str:
    # Katakana -> hiragana
    kana = "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in kana)
    text = ""
    for c in kana:
        if c in "ゃゅょ" and text.endswith("i"):
            # き + ゃ -> kya, but し + ゃ -> sha
            text = text[:-1] + ("" if text.endswith(("shi", "chi", "ji")) else "y") + {"ゃ": "a", "ゅ": "u", "ょ": "o"}[c]
        else:
            text += _ROMAJI.get(c, c)
    # っ doubles what follows: gakkō, matcha.
    return re.sub("っ(.)", lambda m: ("t" if m[1] == "c" else m[1]) + m[1], text)


def _short_vowels(romaji: str) -> str:
    """Long vowels are written in several ways: ō is おう or おお."""
    plain = "".join(c for c in unicodedata.normalize("NFD", romaji.lower()) if c.isalpha())
    return re.sub("ou|oo", "o", re.sub(r"([aeiu])\1", r"\1", plain))


def is_same(kana: str, romaji: str) -> bool:
    return _short_vowels(_romaji(kana)) == _short_vowels(romaji)
