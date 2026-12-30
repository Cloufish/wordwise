"""The languages Wordwise knows, and what is different about each.

Codes are ISO 639-1, with a region where it matters: "pt" is the Portuguese of Portugal,
"pt-br" that of Brazil. Other codes work as well, as far as the dictionary has the language.
"""

from __future__ import annotations

from typing import Dict, NamedTuple


class Language(NamedTuple):
    name: str
    # What the image sites call it: Pexels a locale, Pixabay a code. Empty if they can't
    # search in it.
    pexels: str = ""
    pixabay: str = ""
    # Whether nouns have a grammatical gender.
    has_gender: bool = True
    # Whether words change their form at all.
    has_forms: bool = True


KNOWN: Dict[str, Language] = {
    "ar": Language("Arabic"),
    "zh": Language("Chinese (Mandarin)", "zh-CN", "zh", has_gender=False, has_forms=False),
    "nl": Language("Dutch", "nl-NL", "nl"),
    "en": Language("English", "en-US", "en", has_gender=False),
    "fr": Language("French", "fr-FR", "fr"),
    "de": Language("German", "de-DE", "de"),
    "el": Language("Greek", "el-GR", "el"),
    "it": Language("Italian", "it-IT", "it"),
    "ja": Language("Japanese", "ja-JP", "ja", has_gender=False),
    "ko": Language("Korean", "ko-KR", "ko", has_gender=False),
    "pl": Language("Polish", "pl-PL", "pl"),
    "pt-br": Language("Portuguese (Brazil)", "pt-BR", "pt"),
    "pt": Language("Portuguese (Portugal)", "pt-BR", "pt"),
    "es": Language("Spanish", "es-ES", "es"),
    "vi": Language("Vietnamese", "vi-VN", "vi", has_gender=False, has_forms=False),
}


def base(code: str) -> str:
    """The code without its region: "pt-br" -> "pt"."""
    return code.split("-")[0]


def get(code: str) -> Language:
    return KNOWN.get(code) or KNOWN.get(base(code)) or Language(code)


def label(code: str) -> str:
    return f"{KNOWN[code].name} ({code})" if code in KNOWN else code


# What the IPA field gets as well.
_READINGS = {"zh": "pinyin", "ja": "kana", "ar": "spelling with vowel marks"}


def remark(code: str) -> str:
    """What to know about a language when choosing fields, if anything."""
    language = get(code)
    lines = []
    if base(code) in _READINGS:
        lines.append(f"The IPA field also gets the {_READINGS[base(code)]}.")
    if not language.has_forms:
        lines.append(f"{language.name} has no grammatical gender or irregular forms, so those fields stay blank.")
    elif not language.has_gender:
        lines.append(f"{language.name} has no grammatical gender, so that field stays blank.")
    return " ".join(lines)


def code_from(entered: str) -> str:
    """The code for what someone chose or typed: "Greek (el)", "Greek" or "el"."""
    entered = entered.strip().lower()
    for code, language in KNOWN.items():
        if entered in (label(code).lower(), language.name.lower()):
            return code
    return entered
