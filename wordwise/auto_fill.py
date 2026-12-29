"""Runs the daily automatic fill (see daily.py) while Anki is open, and sorts new cards after it."""

from __future__ import annotations

import html
import threading
import time
from datetime import date
from typing import List, Optional

from aqt import gui_hooks, mw
from aqt.operations import CollectionOp, QueryOp
from aqt.qt import QTimer
from aqt.utils import tooltip

from . import card_order, config_schema, daily
from .misses import Misses

_CHECK_EVERY_MS = 20_000
# After a fill that was interrupted, failed or had no internet.
_RETRY_SECONDS = 30 * 60
_TOOLTIP_MS = 6_000


class _Fill:
    """One day's fill."""

    def __init__(self) -> None:
        self.day = date.today()
        self.anki_profile = mw.pm.name
        self.fetched: List[daily.Fetched] = []
        self.problems: List[str] = []
        # Set once everything is looked up and only saving is left.
        self.outcome: Optional[daily.Outcome] = None
        self.error: Optional[Exception] = None
        self.saving = False
        self.stopped = False


def _in_main_window() -> bool:
    return mw.app.activeWindow() in (None, mw)


def _can_sort() -> bool:
    # When the order changes during a review, Anki replaces the card on the screen.
    return mw.state != "review" and _in_main_window() and not mw.progress.busy()


def _tell(text: str) -> None:
    tooltip(html.escape(text).replace("\n", "<br>"), period=_TOOLTIP_MS, parent=mw)


class _AutoFill:
    def __init__(self) -> None:
        self._fill: Optional[_Fill] = None
        self._not_before = 0.0
        self._profile_open = False
        # When to sort new cards; None if there is no need.
        self._sort_from: Optional[float] = None

    def on_profile_open(self) -> None:
        self._profile_open = True
        self._not_before = 0.0

    def on_profile_close(self) -> None:
        # Called before Anki syncs, so what was fetched so far is synced as well.
        self._profile_open = False
        self.stop()
        if self._sort_from is not None:
            self._sort_from = None
            card_order.apply(mw.col, card_order.plan(mw.col, config_schema.get_config()))

    def check(self) -> None:
        """Called regularly: start, save or do nothing."""
        # Anki is busy while it syncs, for example.
        if not self._profile_open or mw.col is None or mw.progress.busy():
            return
        if self._fill is not None:
            self._save_if_possible(self._fill)
        elif self._sort_from is not None and time.time() >= self._sort_from and _can_sort():
            self._sort()
        elif time.time() >= self._not_before and daily.is_due(mw.pm.name, date.today()):
            cfg = config_schema.get_config()
            if cfg["auto_fill"] and cfg["profiles"]:
                self._start(cfg)

    def _start(self, cfg) -> None:
        fill = self._fill = _Fill()
        misses = Misses()

        def on_prepared(prepared: daily.Prepared) -> None:
            if fill.stopped:
                return
            fill.problems = prepared.problems
            # Not one of Anki's collection tasks: those run one at a time, so answering
            # a card would have to wait for the websites.
            threading.Thread(target=fetch, args=(mw.col, prepared.notes), daemon=True).start()

        def fetch(col, notes) -> None:
            outcome, error = daily.Outcome(), None
            try:
                outcome = daily.fetch(col, notes, cfg, misses, fill.fetched, lambda: fill.stopped)
            except Exception as e:
                error = e
            mw.taskman.run_on_main(lambda: on_fetched(outcome, error))

        def on_fetched(outcome: daily.Outcome, error: Optional[Exception]) -> None:
            fill.outcome, fill.error = outcome, error
            self.check()

        QueryOp(parent=mw, op=lambda col: daily.prepare(col, cfg, misses), success=on_prepared).failure(
            lambda error: self._finish(fill, 0, error)
        ).run_in_background()

    def _save_if_possible(self, fill: _Fill) -> None:
        # Saving reloads the note in an open editor, which could disturb typing.
        # The next check tries again.
        if fill.outcome is None or fill.saving or not _in_main_window():
            return
        if not fill.fetched:
            self._finish(fill, 0, fill.error)
            return
        fill.saving = True
        CollectionOp(mw, lambda col: daily.save(col, fill.fetched)).success(
            lambda saved: self._finish(fill, saved.count, fill.error)
        ).failure(lambda error: self._finish(fill, 0, error)).run_in_background()

    def _finish(self, fill: _Fill, count: int, error: Optional[Exception]) -> None:
        if fill.stopped:
            return
        self._fill = None
        self._not_before = time.time() + _RETRY_SECONDS
        outcome = fill.outcome or daily.Outcome()
        if error is None and not outcome.offline:
            try:
                daily.mark_done(fill.anki_profile, fill.day)
            except OSError:
                pass  # Only means that it runs again later today.
        text = daily.message(count, outcome, fill.problems)
        if error is not None:
            text = f"{text}\nWordwise's daily fill failed: {error}".strip()
        if text:
            _tell(text)
        if config_schema.get_config()["auto_sort"]:
            # Leave time to read the message above, because the next one replaces it.
            self._sort_from = time.time() + _TOOLTIP_MS / 1000

    def _sort(self) -> None:
        self._sort_from = None
        cfg, planned_col = config_schema.get_config(), mw.col

        def on_planned(plan: card_order.Plan) -> None:
            if mw.col is not planned_col or not plan.queues:
                return
            if not _can_sort():
                self._sort_from = time.time()
                return
            CollectionOp(mw, lambda col: card_order.apply(col, plan)).success(
                lambda _: _tell(daily.sorted_message(plan))
            ).run_in_background()

        QueryOp(parent=mw, op=lambda col: card_order.plan(col, cfg), success=on_planned).run_in_background()

    def stop(self) -> None:
        """Save what was fetched so far and leave the rest for later."""
        fill, self._fill = self._fill, None
        if fill is None:
            return
        fill.stopped = True
        self._not_before = time.time() + _RETRY_SECONDS
        saved = daily.save(mw.col, list(fill.fetched))
        if saved.count and self._profile_open:
            mw.update_undo_actions()
            gui_hooks.operation_did_execute(saved.changes, None)


_auto_fill = _AutoFill()
# A fill started by hand takes over from the automatic one.
stop = _auto_fill.stop


def setup() -> None:
    gui_hooks.profile_did_open.append(_auto_fill.on_profile_open)
    gui_hooks.profile_will_close.append(_auto_fill.on_profile_close)
    timer = QTimer(mw)
    timer.timeout.connect(_auto_fill.check)
    timer.start(_CHECK_EVERY_MS)
