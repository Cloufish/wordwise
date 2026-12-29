"""Editor toolbar button: fetch all fields of the single note being edited."""

from __future__ import annotations

from aqt import gui_hooks, mw
from aqt.editor import Editor
from aqt.operations import QueryOp
from aqt.utils import showWarning, tooltip

from . import config_schema, fetcher, profiles
from .misses import Misses


def _on_success(editor: Editor, result: fetcher.FetchResult) -> None:
    if result.missing_fields:
        names = ", ".join(result.missing_fields)
        showWarning(
            f"This note type has no field named: {names}. Update the profile in Tools ▸ Wordwise Settings….",
            parent=editor.parentWindow,
        )
        return
    if result.skipped_no_word:
        tooltip("Wordwise: word field is empty, nothing to fetch.", parent=editor.parentWindow)
        return

    if editor.note.id:
        mw.col.update_note(editor.note)
    editor.loadNoteKeepingFocus()

    parts = []
    if result.frequency_set:
        parts.append("frequency set")
    if result.image_set:
        parts.append("image set")
    if result.gender_set:
        parts.append("gender set")
    if result.ipa_set:
        parts.append("IPA set")
    if result.forms_set:
        parts.append("irregular forms set")
    if result.audio_set:
        parts.append("pronunciation set")
    if result.translation_set:
        parts.append("translation set")
    if not parts and result.errors:
        parts.append("failed (" + "; ".join(result.errors) + ")")
    elif result.translation_error:
        parts.append(f"translation failed ({result.translation_error})")
    if result.forms_regular:
        parts.append("no irregular forms")
    if not parts:
        parts.append("nothing new (already filled or not found)")
    tooltip("Wordwise: " + ", ".join(parts), parent=editor.parentWindow)


def _fetch_current_note(editor: Editor) -> None:
    note = editor.note
    if note is None:
        return

    note_type_name = note.note_type()["name"]
    cfg = config_schema.get_config()
    # In the Add window the note has no cards yet, so use the deck chosen there.
    deck_chooser = getattr(editor.parentWindow, "deck_chooser", None)
    adding_to_deck = getattr(deck_chooser, "selected_deck_id", None)
    profile = profiles.ProfileFinder(mw.col, cfg["profiles"]).for_note(note, adding_to_deck)
    if profile is None:
        showWarning(
            f'No Wordwise profile configured for note type "{note_type_name}" in this deck. '
            "Use Tools ▸ Wordwise Settings… to add one.",
            parent=editor.parentWindow,
        )
        return

    overwrite = cfg.get("overwrite_existing", False)
    QueryOp(
        parent=editor.parentWindow,
        op=lambda col: fetcher.fetch_for_note(col, note, profile, cfg, Misses(search_again=True), overwrite),
        success=lambda result: _on_success(editor, result),
    ).with_progress("Wordwise: fetching…").run_in_background()


def _on_editor_did_init_buttons(buttons: list, editor: Editor) -> None:
    button = editor.addButton(
        icon=None,
        cmd="wordwise_fetch",
        func=_fetch_current_note,
        tip="Wordwise: Fetch All Fields",
        label="WW",
    )
    buttons.append(button)


def setup() -> None:
    gui_hooks.editor_did_init_buttons.append(_on_editor_did_init_buttons)
