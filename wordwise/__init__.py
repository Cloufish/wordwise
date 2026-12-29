"""Wordwise: fetch word frequency and a memory-aid image into Anki notes."""

from aqt import mw
from aqt.qt import QAction

from . import auto_fill, browser_action, editor_button, sort_cards
from .settings_dialog import open_settings_dialog

_settings_action = QAction("Wordwise Settings…", mw)
_settings_action.triggered.connect(open_settings_dialog)
mw.form.menuTools.addAction(_settings_action)

_fill_action = QAction("Wordwise: Fill Missing Fields…", mw)
_fill_action.triggered.connect(lambda: browser_action.fill_missing_fields())
mw.form.menuTools.addAction(_fill_action)

_sort_action = QAction("Wordwise: Sort New Cards by Frequency…", mw)
_sort_action.triggered.connect(lambda: sort_cards.sort_new_cards())
mw.form.menuTools.addAction(_sort_action)

# Make the "Config" button in Tools > Add-ons open the same dialog,
# instead of Anki's raw JSON config editor.
mw.addonManager.setConfigAction(__name__, open_settings_dialog)

browser_action.setup()
editor_button.setup()
auto_fill.setup()
