"""Menu actions that fetch for many notes: those selected in the Browser, or all with blank fields."""

from __future__ import annotations

from aqt import gui_hooks, mw
from aqt.browser import Browser
from aqt.operations import QueryOp
from aqt.qt import QAction
from aqt.utils import askUser, showInfo, showWarning

from . import auto_fill, bulk, config_schema, forvo, images, scan, translate
from .misses import RETRY_DAYS, Misses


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


def _show_summary(parent, summary: bulk.BulkSummary, overwrite: bool, total: int) -> None:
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
        f"IPA set: {summary.updated_ipa}  (not found: {summary.not_found_ipa})\n"
        f"Irregular forms set: {summary.updated_forms}  (regular or not found: {summary.not_found_forms})\n"
        f"Pronunciation set: {summary.updated_audio}  (not found: {summary.not_found_audio})\n"
        f"Translation set: {summary.updated_translation}\n"
        f"Skipped (empty word field): {summary.skipped_no_word}\n"
        f"Skipped (no profile for note type and deck): {summary.skipped_no_profile}"
    )
    if summary.problems:
        text += "\n\nFix in Tools ▸ Wordwise Settings…:\n" + "\n".join(summary.problems)
    if summary.skipped_missing_fields:
        text += (
            f"\nSkipped (field not in note type): {summary.skipped_missing_fields}"
            f"\n\n{summary.last_missing_field}. Update the profile in Tools ▸ Wordwise Settings…."
        )
    if summary.last_image_error:
        text += f"\n\nLast image error seen: {summary.last_image_error}"
    if summary.images_stopped:
        text += (
            f"\nThe remaining images were skipped, to keep your {summary.image_site} key safe. "
            "Check the key, or wait an hour, then run Tools ▸ Wordwise: Fill Missing Fields… to continue."
        )
    elif summary.images_left:
        text += (
            f"\n\nImages left because of the hourly limit of {summary.image_site}: {summary.images_left}. "
            "Run Tools ▸ Wordwise: Fill Missing Fields… later to continue."
        )
    if summary.last_dictionary_error:
        text += f"\n\nLast dictionary error seen: {summary.last_dictionary_error}"
    if summary.dictionary_stopped:
        text += (
            "\nThe remaining genders, IPA and irregular forms were skipped. "
            "Run Tools ▸ Wordwise: Fill Missing Fields… in an hour to continue."
        )
    if summary.last_audio_error:
        text += f"\n\nLast pronunciation error seen: {summary.last_audio_error}"
    if summary.audio_stopped:
        text += (
            "\nThe remaining pronunciations were skipped. Once this is resolved or the daily limit resets, "
            "run Tools ▸ Wordwise: Fill Missing Fields… to continue."
        )
    if summary.last_translation_error:
        text += f"\n\nLast translation error seen: {summary.last_translation_error}"
    if summary.translation_stopped:
        text += (
            "\nThe remaining translations were skipped. Once this is resolved, "
            "run Tools ▸ Wordwise: Fill Missing Fields… to continue."
        )
    if summary.updated_image:
        text += "\n\nPhotos provided by Pexels (www.pexels.com) and Pixabay (pixabay.com)."
    showInfo(text, parent=parent)


def _fetch_selected(browser: Browser) -> None:
    note_ids = browser.selected_notes()
    if not note_ids:
        showWarning("No notes selected.", parent=browser)
        return

    cfg = config_schema.get_config()
    if not cfg["profiles"]:
        showWarning("No Wordwise profiles configured. Use Tools ▸ Wordwise Settings… first.", parent=browser)
        return
    if not cfg["pexels_api_key"] and not cfg["pixabay_api_key"]:
        showWarning(
            "No Pexels or Pixabay API key configured. Other fields will still be fetched, "
            "but images will be skipped until you add at least one key in Tools ▸ Wordwise Settings….",
            parent=browser,
        )

    auto_fill.stop()
    # The notes were picked by hand, so also repeat searches that found nothing before.
    misses = Misses(search_again=True)
    _start_bulk_fetch(browser, note_ids, cfg, cfg.get("overwrite_existing", False), misses, browser.table.reset)


def _start_bulk_fetch(parent, note_ids, cfg, overwrite: bool, misses: Misses, refresh) -> None:
    def on_success(summary: bulk.BulkSummary) -> None:
        refresh()
        mw.update_undo_actions()
        _show_summary(parent, summary, overwrite, len(note_ids))

    QueryOp(
        parent=parent,
        op=lambda col: bulk.run(col, note_ids, cfg, overwrite, misses, _update_progress, _want_cancel),
        success=on_success,
    ).with_progress("Wordwise: fetching…").run_in_background()


def _left_out(found: scan.ScanResult) -> str:
    lines = []
    if found.known_misses:
        lines.append(
            f"{found.known_misses}, because a search in the last {RETRY_DAYS} days found nothing. "
            "To search again now, select the notes in the Browser."
        )
    if found.not_in_list:
        lines.append(f"{found.not_in_list}, because the word isn't in your frequency list.")
    return "\n\nBlank fields left out:\n" + "\n".join(lines) if lines else ""


def _on_scan_done(found: scan.ScanResult, cfg, misses: Misses) -> None:
    problems = ""
    if found.problems:
        problems = "\n\nNot scanned (fix in Tools ▸ Wordwise Settings…):\n" + "\n".join(found.problems)
    if not found.note_ids:
        showInfo("Wordwise: there are no missing fields to fill." + _left_out(found) + problems, parent=mw)
        return

    counts = "\n".join(f"{name}: {count}" for name, count in found.blank_counts.items())
    text = f"Notes with missing fields: {len(found.note_ids)}\n\n{counts}"
    wait = images.wait(cfg, found.image_lookups) if found.image_lookups else 0
    if wait > 0:
        text += (
            f"\n\nWordwise sends {images.first_site(cfg).capitalize()} at most {images.HOURLY_LIMIT} searches an hour, "
            f"so the last images take about {bulk.format_duration(wait)}. Everything else is filled first, "
            "and you can cancel partway; notes already filled are kept."
        )
    if found.audio_lookups:
        text += (
            f"\n\nPronunciations to look up on Forvo: {found.audio_lookups}. "
            f"Each takes up to 2 requests, and {forvo.requests_left()} of today's {forvo.DAILY_LIMIT} are left."
        )
    if found.translation_characters:
        text += (
            f"\n\nSentences to send to DeepL: {found.translation_characters:,} characters. "
            f"Its free plan allows {translate.FREE_CHARACTERS_PER_MONTH:,} a month."
        )
    text += _left_out(found) + problems + "\n\nFill them now? Existing values are never changed."
    if askUser(text, parent=mw):
        _start_bulk_fetch(mw, found.note_ids, cfg, False, misses, mw.reset)


def fill_missing_fields() -> None:
    """Scan every configured note type and offer to fill the blanks."""
    if mw.col is None:
        return
    cfg = config_schema.get_config()
    if not cfg["profiles"]:
        showWarning("No Wordwise profiles configured. Use Tools ▸ Wordwise Settings… first.", parent=mw)
        return
    auto_fill.stop()
    misses = Misses()
    QueryOp(
        parent=mw,
        op=lambda col: scan.find_incomplete_notes(col, cfg, misses),
        success=lambda found: _on_scan_done(found, cfg, misses),
    ).with_progress("Wordwise: scanning for missing fields…").run_in_background()


def _on_browser_menus_did_init(browser: Browser) -> None:
    action = QAction("Wordwise: Fetch All Fields", browser)
    action.triggered.connect(lambda: _fetch_selected(browser))
    browser.form.menu_Notes.addAction(action)


def setup() -> None:
    gui_hooks.browser_menus_did_init.append(_on_browser_menus_did_init)
