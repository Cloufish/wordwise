FIELDS = ("Word", "Frequency", "Image", "Gender", "Audio", "Definition")
CFG = {"pexels_api_key": "key", "pixabay_api_key": "", "forvo_api_key": ""}


def make_note(col, **values):
    if not col.models.by_name("Test"):
        notetype = col.models.new("Test")
        for name in FIELDS:
            col.models.add_field(notetype, col.models.new_field(name))
        template = col.models.new_template("Card")
        template["qfmt"] = "{{Word}}"
        col.models.add_template(notetype, template)
        col.models.add_dict(notetype)
    note = col.new_note(col.models.by_name("Test"))
    for name, value in values.items():
        note[name] = value
    return note
