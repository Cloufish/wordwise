"""An example word for each language, to show in the settings what a profile will fill in.

The IPA, genders and irregular forms are what the dictionary answered in December 2026.
"""

from __future__ import annotations

from typing import Dict, NamedTuple, Tuple

from . import dictionary, fetcher, frequency, languages

FORMS_KEYS = ("forms_field_1", "forms_field_2", "forms_field_3")


class Example(NamedTuple):
    # Letters that tell the language apart from others, for the cover of its profile.
    letter: str
    word: str
    # The word is between asterisks, in the form the sentence uses.
    sentence: str
    definition: str
    ipa: str
    # In English. Empty for English itself.
    translation: str = ""
    gender: str = ""
    forms: Tuple[str, ...] = ()


_BREAD = Example(
    "ã", "o pão", "Comprei dois *pães* na padaria.", "(n.) bread", "[ˈpɐ̃w̃]",
    "I bought two loaves at the bakery.", "masculine", ("pães",),
)  # fmt: skip

KNOWN: Dict[str, Example] = {
    "ar": Example(
        "ع", "كِتَاب", "وضعت *الكتاب* على الطاولة.", "(n.) book", "كِتَاب [ki.taːb]",
        "I put the book on the table.", "masculine", ("كُتُب",),
    ),
    "zh": Example("字", "学习", "我每天晚上*学习*中文。", "(v.) to study", "xuéxí [ɕy̯ɛ³⁵ ɕi³⁵]", "I study Chinese every evening."),
    "nl": Example(
        "ij", "het schip", "Het *schip* vaart de haven binnen.", "(n.) ship", "[sxɪp]",
        "The ship is sailing into the harbour.", "neuter", ("schepen",),
    ),
    "en": Example("th", "the mouse", "Two *mice* ran across the kitchen.", "(n.) a small rodent", "[maʊs]", forms=("mice",)),
    "fr": Example(
        "ç", "l’œil", "Il garde un *œil* sur le lait.", "(n.) eye", "[œj]",
        "He is keeping an eye on the milk.", "masculine", ("yeux",),
    ),
    "de": Example(
        "ß", "der Leuchtturm", "Der *Leuchtturm* weist den Schiffen den Weg.", "(n.) lighthouse", "[ˈlɔʏ̯ç(t)ˌtʊʁm]",
        "The lighthouse shows the ships the way.", "masculine", ("Leuchttürme",),
    ),
    "el": Example(
        "ω", "ο άνθρωπος", "Οι *άνθρωποι* περιμένουν το λεωφορείο.", "(n.) human, person", "[ˈan.θɾo.pos]",
        "The people are waiting for the bus.", "masculine", ("άνθρωποι",),
    ),
    "it": Example(
        "è", "l’uovo", "Compro sei *uova* al mercato.", "(n.) egg", "[ˈwɔ.vo]",
        "I am buying six eggs at the market.", "masculine", ("uova",),
    ),
    "ja": Example(
        "あ", "食べる", "昨日、友達と一緒に寿司を*食べました*。", "(v.) to eat", "たべる [ta̠be̞ɾɯ̟]",
        "I ate sushi with my friends yesterday.", forms=("食べます", "食べて", "食べない"),
    ),
    "ko": Example(
        "한", "춥다", "오늘은 날씨가 정말 *추워요*.", "(adj.) cold", "[t͡ɕʰup̚t͈a̠]",
        "The weather is really cold today.", forms=("추워요", "추웠어요", "추우니"),
    ),
    "pl": Example(
        "ł", "książka", "Te *książki* są bardzo ciekawe.", "(n.) book", "[ˈkɕɔw̃ʂ.ka]",
        "These books are very interesting.", "feminine", ("książki",),
    ),
    "pt-br": _BREAD,
    "pt": _BREAD,
    "es": Example(
        "ñ", "la luz", "Apaga la *luz*, por favor.", "(n.) light", "[ˈluθ]",
        "Turn off the light, please.", "feminine", ("luces",),
    ),
    "vi": Example(
        "đ", "trường học", "*Trường học* của tôi ở gần nhà.", "(n.) school", "[t͡ɕɨəŋ˨˩ hawk͡p̚˧˨ʔ]", "My school is near home.",
    ),
}  # fmt: skip


def get(code: str) -> Example:
    """For a language without an example, one that says what kind of content goes where."""
    known = KNOWN.get(code) or KNOWN.get(languages.base(code))
    return known or Example(code, "Word", "A sentence with the *word* in it.", "Definition", "[IPA]", "The sentence in English")


def split_sentence(sentence: str) -> Tuple[str, str, str]:
    """The text before the marked word, the word and the text after it."""
    before, _, rest = sentence.partition("*")
    word, _, after = rest.partition("*")
    return before, word, after


def content(profile: dict) -> Dict[str, str]:
    """What the example looks like with this profile: profile key -> text in that field.

    Fields that the profile doesn't use, or that stay blank in its language, are left out.
    """
    example = get(profile.get("gender_language") or dictionary.DEFAULT_LANGUAGE)
    shown = {"word_field": example.word}
    if profile.get("sentence_field"):
        shown["sentence_field"] = example.sentence
    if profile.get("image_search_field"):
        shown["image_search_field"] = example.definition

    # The same reading of a note as when filling it, so that the example can't promise more.
    note = {profile[key]: text.replace("*", "") for key, text in reversed(list(shown.items()))}
    source = fetcher.read_source(note, profile)

    if profile.get("frequency_field"):
        shown["frequency_field"] = _frequency(profile, source)
    if profile.get("image_field"):
        searchable = source.meaning or languages.get(source.language).pexels or source.language not in languages.KNOWN
        shown["image_field"] = f"Photo of “{source.image_query}”" if searchable else "No photo without a definition"
    if profile.get("gender_field") and example.gender:
        shown["gender_field"] = example.gender
    if profile.get("ipa_field"):
        shown["ipa_field"] = example.ipa
    keys = [key for key in FORMS_KEYS if profile.get(key)]
    if keys and example.forms:
        spread = fetcher.spread(example.forms, keys)
        shown.update({key: form for key, form in spread.items() if form})
    if profile.get("audio_field"):
        shown["audio_field"] = "A recording of the word"
    if profile.get("translation_field") and source.sentence:
        target = profile.get("translation_language") or "en"
        in_english = languages.base(target) == "en" and example.translation
        shown["translation_field"] = example.translation if in_english else f"The sentence in {languages.get(target).name}"
    return shown


def _frequency(profile: dict, source: fetcher.Source) -> str:
    path = profile.get("frequency_list_path")
    if not path:
        return "Choose a frequency list"
    try:
        frequency.load_list(path)
    except (OSError, ValueError):
        return "Can’t read the frequency list"
    return fetcher.frequency_rank(profile, source) or "Not in the frequency list"
