"""Bulk fetching: for notes selected in the Browser, or all notes with blank fields."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List

from aqt import gui_hooks, mw
from aqt.browser import Browser
from aqt.operations import QueryOp
from aqt.qt import QAction
from aqt.utils import askUser, showInfo, showWarning

from . import config_schema, fetcher, forvo, images, profiles, scan


@dataclass
class BulkSummary:
    notes_touched: int = 0
    updated_frequency: int = 0
    updated_image: int = 0
    not_found_frequency: int = 0
    not_found_image: int = 0
    skipped_no_word: int = 0
    skipped_no_profile: int = 0
    skipped_missing_fields: int = 0
    last_missing_field: str = ""
    last_image_error: str = ""
    updated_gender: int = 0
    not_found_gender: int = 0
    last_gender_error: str = ""
    updated_audio: int = 0
    not_found_audio: int = 0
    last_audio_error: str = ""
    audio_stopped: bool = False
    cancelled: bool = False
    notes_processed: int = 0
    problems: List[str] = field(default_factory=list)


def _update_progress(label: str, value: int, max_: int) -> None:
    # Progress reporting is a nice-to-have, not core to the fetch itself — never
    # let a problem here (e.g. an Anki version quirk) abort the whole operation.
    try:
        mw.taskman.run_on_main(lambda: mw.progress.update(label=label, value=value, max=max_))
    except Exception:
        pass


def _want_cancel() -> bool:
    try:
        return mw.progress.want_cancel()
    except Exception:
        return False


def _run_bulk_fetch(col, note_ids, cfg, overwrite: bool) -> BulkSummary:
    summary = BulkSummary()
    total = len(note_ids)
    finder = profiles.ProfileFinder(col, cfg["profiles"])
    summary.problems = finder.problems
    # Profiles Forvo refused a request for (e.g. daily limit reached): stop asking.
    forvo_refused = set()
    for i, nid in enumerate(note_ids, start=1):
        if _want_cancel():
            summary.cancelled = True
            break

        note = col.get_note(nid)
        note_type_name = note.note_type()["name"]
        profile = finder.for_note(note)

        preview_word = ""
        if profile and profile["word_field"] in note:
            preview_word = fetcher.plain_text(note[profile["word_field"]])
        label = f"Wordwise: note {i}/{total}" + (f" — {preview_word}" if preview_word else "")
        _update_progress(label, i, total)

        summary.notes_processed += 1
        if profile is None:
            summary.skipped_no_profile += 1
            continue

        result = fetcher.fetch_for_note(
            col,
            note,
            profile,
            cfg["pexels_api_key"],
            cfg["pixabay_api_key"],
            overwrite=overwrite,
            forvo_api_key=None if id(profile) in forvo_refused else cfg["forvo_api_key"],
        )
        if result.missing_fields:
            summary.skipped_missing_fields += 1
            summary.last_missing_field = f'"{result.missing_fields[0]}" in note type "{note_type_name}"'
            continue
        if result.skipped_no_word:
            summary.skipped_no_word += 1
            continue

        if (
            result.frequency_set
            or result.image_set
            or result.gender_set
            or result.gender_cleared
            or result.audio_set
        ):
            col.update_note(note)
            summary.notes_touched += 1
        if result.frequency_set:
            summary.updated_frequency += 1
        if result.frequency_not_found:
            summary.not_found_frequency += 1
        if result.image_set:
            summary.updated_image += 1
        if result.image_not_found:
            summary.not_found_image += 1
            if result.image_error:
                summary.last_image_error = result.image_error
        if result.gender_set:
            summary.updated_gender += 1
        if result.gender_not_found:
            summary.not_found_gender += 1
            if result.gender_error:
                summary.last_gender_error = result.gender_error
        if result.audio_set:
            summary.updated_audio += 1
        if result.audio_not_found:
            summary.not_found_audio += 1
            if result.audio_error and not summary.audio_stopped:
                summary.last_audio_error = result.audio_error
        if result.audio_rejected:
            forvo_refused.add(id(profile))
            summary.audio_stopped = True
    return summary


def _show_summary(summary: BulkSummary, overwrite: bool, total: int) -> None:
    mode = "overwrite existing values" if overwrite else "skip existing values"
    heading = (
        f"Wordwise fetch cancelled after {summary.notes_processed}/{total} notes."
        if summary.cancelled
        else "Wordwise fetch complete."
    )
    text = (
        f"{heading}\n\n"
        f"Mode: {mode}\n"
        f"Notes updated: {summary.notes_touched}\n"
        f"Frequency set: {summary.updated_frequency}  (not found: {summary.not_found_frequency})\n"
        f"Image set: {summary.updated_image}  (not found: {summary.not_found_image})\n"
        f"Gender set: {summary.updated_gender}  (not found: {summary.not_found_gender})\n"
        f"Pronunciation set: {summary.updated_audio}  (not found: {summary.not_found_audio})\n"
        f"Skipped (empty word field): {summary.skipped_no_word}\n"
        f"Skipped (no profile for note type and deck): {summary.skipped_no_profile}"
    )
    if summary.problems:
        text += "\n\nFix in Tools ▸ Wordwise Settings…:\n" + "\n".join(summary.problems)
    if summary.skipped_missing_fields:
        text += (
            f"\nSkipped (field not in note type): {summary.skipped_missing_fields}"
            f"\n\nMissing field: {summary.last_missing_field}. Update the profile in Tools ▸ Wordwise Settings…."
        )
    if summary.last_image_error:
        text += f"\n\nLast image error seen: {summary.last_image_error}"
    if summary.last_gender_error:
        text += f"\n\nLast gender error seen: {summary.last_gender_error}"
    if summary.last_audio_error:
        text += f"\n\nLast pronunciation error seen: {summary.last_audio_error}"
    if summary.audio_stopped:
        text += (
            "\nThe remaining pronunciations were skipped. Once this is resolved or the daily limit resets, "
            "run Tools ▸ Wordwise: Fill Missing Fields… to continue."
        )
    showInfo(text)


def _fetch_selected(browser: Browser) -> None:
    note_ids = browser.selected_notes()
    if not note_ids:
        showWarning("No notes selected.")
        return

    cfg = config_schema.get_config()
    if not cfg["profiles"]:
        showWarning("No Wordwise profiles configured. Use Tools ▸ Wordwise Settings… first.")
        return
    if not cfg["pexels_api_key"] and not cfg["pixabay_api_key"]:
        showWarning(
            "No Pexels or Pixabay API key configured. Other fields will still be fetched, "
            "but images will be skipped until you add at least one key in Tools ▸ Wordwise Settings…."
        )

    _start_bulk_fetch(browser, note_ids, cfg, cfg.get("overwrite_existing", False), browser.table.reset)


def _start_bulk_fetch(parent, note_ids, cfg, overwrite: bool, refresh) -> None:
    def on_success(summary: BulkSummary) -> None:
        refresh()
        _show_summary(summary, overwrite, len(note_ids))

    QueryOp(
        parent=parent,
        op=lambda col: _run_bulk_fetch(col, note_ids, cfg, overwrite),
        success=on_success,
    ).with_progress("Wordwise: fetching…").run_in_background()


def _format_duration(seconds: float) -> str:
    minutes = max(1, round(seconds / 60))
    if minutes < 60:
        return f"{minutes} min"
    return f"{minutes // 60} h {minutes % 60} min"


def _on_scan_done(found: scan.ScanResult, cfg) -> None:
    problems = ""
    if found.problems:
        problems = "\n\nNot scanned (fix in Tools ▸ Wordwise Settings…):\n" + "\n".join(found.problems)
    if not found.note_ids:
        showInfo("Wordwise: no notes with missing fields found." + problems)
        return

    counts = "\n".join(f"{name}: {count}" for name, count in found.blank_counts.items())
    text = f"Notes with missing fields: {len(found.note_ids)}\n\n{counts}"
    if found.image_lookups and cfg["pexels_api_key"]:
        duration = _format_duration(found.image_lookups * images.PEXELS_SECONDS_PER_REQUEST)
        text += (
            f"\n\nImage searches are rate-limited, so this can take about {duration}. "
            "You can cancel partway; notes already filled are kept."
        )
    if found.audio_lookups:
        text += (
            f"\n\nPronunciations to look up on Forvo: {found.audio_lookups}. "
            f"Each takes up to 2 requests, and {forvo.requests_left()} of today's {forvo.DAILY_LIMIT} are left."
        )
    text += problems + "\n\nFill them now? Existing values are never changed."
    if askUser(text):
        _start_bulk_fetch(mw, found.note_ids, cfg, False, mw.reset)


def fill_missing_fields() -> None:
    """Scan every configured note type and offer to fill the blanks."""
    if mw.col is None:
        return
    cfg = config_schema.get_config()
    if not cfg["profiles"]:
        showWarning("No Wordwise profiles configured. Use Tools ▸ Wordwise Settings… first.")
        return
    QueryOp(
        parent=mw,
        op=lambda col: scan.find_incomplete_notes(col, cfg),
        success=lambda found: _on_scan_done(found, cfg),
    ).with_progress("Wordwise: scanning for missing fields…").run_in_background()


def _on_browser_menus_did_init(browser: Browser) -> None:
    action = QAction("Wordwise: Fetch Frequency, Image, Gender && Pronunciation", browser)
    action.triggered.connect(lambda: _fetch_selected(browser))
    browser.form.menu_Notes.addAction(action)


def setup() -> None:
    gui_hooks.browser_menus_did_init.append(_on_browser_menus_did_init)
