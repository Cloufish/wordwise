import json
from pathlib import Path

FIELDS = (
    "Word", "Frequency", "Image", "Gender", "Audio", "Definition",
    "IPA", "Forms 1", "Forms 2", "Forms 3", "Sentence", "Translation",
)  # fmt: skip
# What Pixabay answered to a made-up key in December 2026.
WRONG_PIXABAY_KEY = (400, "[ERROR 400] Invalid or missing API key (https://pixabay.com/api/docs/).")
CFG = {"pexels_api_key": "key", "pixabay_api_key": "", "forvo_api_key": "", "deepl_api_key": ""}

# Shortened copies of what freedictionaryapi.com returned in December 2026.
REPLIES = json.loads((Path(__file__).parent / "dictionary_replies.json").read_text(encoding="utf-8"))


def most_in_an_hour(searches):
    times = [t for t, _ in searches]
    return max(sum(start <= t < start + 3600 for t in times) for start in times)


def make_note(col, **values):
    """Field names with a space are written with an underscore: Forms_1."""
    if not col.models.by_name("Test"):
        notetype = col.models.new("Test")
        for name in FIELDS:
            col.models.add_field(notetype, col.models.new_field(name))
        template = col.models.new_template("Card")
        template["qfmt"] = "{{Word}}{{Sentence}}"
        col.models.add_template(notetype, template)
        col.models.add_dict(notetype)
    note = col.new_note(col.models.by_name("Test"))
    for name, value in values.items():
        note[name.replace("_", " ")] = value
    return note
