"""Tools > Wordwise Settings... dialog: per-Note-Type profiles + keys of the online services."""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from aqt import mw
from aqt.qt import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QEvent,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QStyle,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)
from aqt.theme import theme_manager

from . import config_schema, dictionary, fetcher, languages, profiles, services
from .covers import ExampleCard, ProfileList

_NONE = "(none)"
_ALL_DECKS = "(all decks)"
_DELETED_DECK = "(deleted deck)"

# Profile key -> field names to suggest for it.
_FIELDS = {
    "word_field": ("Word",),
    "image_search_field": ("Definition",),
    "sentence_field": ("Sentence",),
    "frequency_field": ("Frequency",),
    "image_field": ("Image",),
    "gender_field": ("Gender",),
    "ipa_field": ("IPA",),
    "forms_field_1": ("Irregular Forms 1", "Irregular Forms"),
    "forms_field_2": ("Irregular Forms 2",),
    "forms_field_3": ("Irregular Forms 3",),
    "audio_field": ("Pronunciation",),
    "translation_field": ("Translation",),
}
_REQUIRED = ("word_field", "image_field")


def _where(profile: dict) -> str:
    """The language, note type and deck of a profile. The language is left out if it's the title."""
    deck_id = profile.get("deck_id")
    deck = (mw.col.decks.name_if_exists(deck_id) or _DELETED_DECK) if deck_id else "all decks"
    language = languages.get(profile.get("gender_language") or dictionary.DEFAULT_LANGUAGE).name
    parts = [profile["note_type"], deck]
    return ", ".join(parts if profiles.title(profile) == language else [language, *parts])


def _row(*widgets) -> QHBoxLayout:
    """Side by side, with the first one the widest. Text becomes a label between them."""
    row = QHBoxLayout()
    for i, widget in enumerate(widgets):
        if isinstance(widget, str):
            row.addWidget(QLabel(widget))
        else:
            row.addWidget(widget, 1 if i else 2)
    return row


def _limit_width(combo: QComboBox) -> None:
    combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
    combo.setMinimumContentsLength(12)


def _note(html: str = "") -> QLabel:
    note = QLabel(html)
    note.setWordWrap(True)
    note.setOpenExternalLinks(True)
    return note


def _warning(html: str = "") -> QLabel:
    warning = _note(html)
    warning.setStyleSheet(f"color: {'#ff8585' if theme_manager.night_mode else '#b3261e'}")
    return warning


def _group(title: str, *rows) -> QGroupBox:
    """Rows are (label, content), or just a widget for the whole width."""
    form = QFormLayout()
    form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
    for row in rows:
        if isinstance(row, tuple):
            form.addRow(*row)
        else:
            form.addRow(row)
    group = QGroupBox(title)
    group.setLayout(form)
    return group


class _LanguageBox(QComboBox):
    """The languages Wordwise knows. Codes of others can be typed in."""

    def __init__(self, code: str = "", placeholder: str = ""):
        super().__init__()
        self.setEditable(True)
        self.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        # Completing what is typed would turn the code "fi" into a language that starts with it.
        self.setCompleter(None)
        for known in languages.KNOWN:
            self.addItem(languages.label(known))
        self.lineEdit().setPlaceholderText(placeholder)
        self.set_code(code)

    def code(self) -> str:
        return languages.code_from(self.currentText())

    def set_code(self, code: str) -> None:
        self.setCurrentIndex(self.findText(languages.label(code)))
        self.setEditText(languages.label(code))


class ProfileEditDialog(QDialog):
    def __init__(self, parent, profile: Optional[dict] = None, others: Optional[List[dict]] = None):
        super().__init__(parent)
        self.setWindowTitle("Wordwise Profile")
        self.profile = dict(profile) if profile else None
        self.others = others or []

        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("optional, e.g. German")

        self.note_type_combo = QComboBox()
        self.note_type_combo.addItems(sorted(mw.col.models.all_names()))

        self.deck_combo = QComboBox()
        self.deck_combo.addItem(_ALL_DECKS, None)
        for deck in mw.col.decks.all_names_and_ids(include_filtered=False):
            self.deck_combo.addItem(deck.name, deck.id)

        # Long names of decks and fields must not make the window wider.
        for combo in (self.note_type_combo, self.deck_combo):
            _limit_width(combo)
        combos: Dict[str, QComboBox] = {key: QComboBox() for key in _FIELDS}
        self.field_combos = combos
        for combo in combos.values():
            _limit_width(combo)

        self.language_box = _LanguageBox(dictionary.DEFAULT_LANGUAGE)
        self.audio_language_box = _LanguageBox(placeholder="same as the words")
        self.translation_language_box = _LanguageBox("en")

        self.path_edit = QLineEdit()
        self.path_edit.setPlaceholderText("Hermit Dave .txt, or a .json array of words")
        self.browse_btn = QPushButton("Browse…")
        self.browse_btn.clicked.connect(self._browse)

        self.remark_label = _note()
        self.problem_label = _warning()
        self.card = ExampleCard()
        self.card.clicked.connect(lambda key: self.field_combos[key].setFocus())

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)

        form = QVBoxLayout()
        form.addWidget(
            _group(
                "Applies to",
                ("Profile name:", self.name_edit),
                ("Note Type:", self.note_type_combo),
                ("Deck and its sub-decks:", self.deck_combo),
            )
        )
        form.addWidget(
            _group(
                "Fields to read",
                ("Word:", combos["word_field"]),
                ("Language of the words:", self.language_box),
                ("Definition:", combos["image_search_field"]),
                ("Sentence:", combos["sentence_field"]),
            )
        )
        form.addWidget(
            _group(
                "Fields to fill",
                ("Frequency:", combos["frequency_field"]),
                ("Frequency list:", _row(self.path_edit, self.browse_btn)),
                ("Image:", combos["image_field"]),
                ("Gender:", combos["gender_field"]),
                ("IPA:", combos["ipa_field"]),
                (
                    "Irregular forms:",
                    _row(combos["forms_field_1"], combos["forms_field_2"], combos["forms_field_3"]),
                ),
                ("Pronunciation:", _row(combos["audio_field"], "in", self.audio_language_box)),
                ("Translation:", _row(combos["translation_field"], "into", self.translation_language_box)),
                self.remark_label,
            )
        )
        form.addStretch()
        self.buttons = buttons
        self._put_together(form)

        if self.profile:
            self._show(self.profile)
        else:
            self._reload_fields(self.note_type_combo.currentText())
        self._watch()
        self._on_change()
        self._fit()

    def _put_together(self, form: QVBoxLayout) -> None:
        """The form on the left, which scrolls on a low screen, and the example card on the right."""
        content = QWidget()
        content.setLayout(form)
        self.form_area = QScrollArea()
        self.form_area.setWidgetResizable(True)
        self.form_area.setFrameShape(QFrame.Shape.NoFrame)
        self.form_area.setWidget(content)

        bottom = QHBoxLayout()
        bottom.setContentsMargins(12, 0, 12, 12)
        bottom.addWidget(self.problem_label, 1)
        bottom.addWidget(self.buttons)
        left = QVBoxLayout()
        left.addWidget(self.form_area, 1)
        left.addLayout(bottom)
        layout = QHBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addLayout(left, 1)
        layout.addWidget(self.card)
        self.setLayout(layout)

    def _watch(self) -> None:
        self.note_type_combo.currentTextChanged.connect(self._reload_fields)
        for combo in (*self.field_combos.values(), self.language_box, self.audio_language_box, self.translation_language_box):
            combo.currentTextChanged.connect(self._on_change)
        self.path_edit.textChanged.connect(self._on_change)
        self.deck_combo.currentIndexChanged.connect(lambda _: self._on_change())

        # Which part of the example card each of these is about.
        self._part_of = {combo: key for key, combo in self.field_combos.items()}
        self._part_of[self.language_box] = "word_field"
        self._part_of[self.path_edit] = "frequency_field"
        self._part_of[self.audio_language_box] = "audio_field"
        self._part_of[self.translation_language_box] = "translation_field"
        for widget in self._part_of:
            widget.installEventFilter(self)

    def _fit(self) -> None:
        """Show the whole form if the screen is high enough. Otherwise it scrolls."""
        wanted = self.form_area.widget().sizeHint()
        scroll_bar = self.style().pixelMetric(QStyle.PixelMetric.PM_ScrollBarExtent)
        self.form_area.setMinimumWidth(max(wanted.width(), 500) + scroll_bar)
        height = wanted.height() + self.buttons.sizeHint().height() + 30
        screen = self.screen()
        self.resize(self.sizeHint().width(), min(height, screen.availableGeometry().height() - 60) if screen else height)

    def eventFilter(self, watched, event) -> bool:
        if event.type() in (QEvent.Type.FocusIn, QEvent.Type.Enter):
            self.card.point_out(self._part_of.get(watched, ""))
        elif event.type() in (QEvent.Type.FocusOut, QEvent.Type.Leave):
            focused = next((key for widget, key in self._part_of.items() if widget.hasFocus()), "")
            self.card.point_out(focused)
        return super().eventFilter(watched, event)

    def _on_change(self, *_) -> None:
        values = self._values()
        self.card.show_profile(values)
        remark = languages.remark(values["gender_language"])
        self.remark_label.setText(remark)
        self.remark_label.setVisible(bool(remark))
        self.problem_label.clear()
        for widget in (self.path_edit, self.browse_btn):
            widget.setEnabled(bool(values["frequency_field"]))
        self.audio_language_box.setEnabled(bool(values["audio_field"]))
        self.translation_language_box.setEnabled(bool(values["translation_field"]))

    def _show(self, profile: dict) -> None:
        self.name_edit.setText(profile.get("name") or "")
        self.note_type_combo.setCurrentText(profile["note_type"])
        self._reload_fields(profile["note_type"])
        deck_id = profile.get("deck_id")
        if deck_id:
            index = self.deck_combo.findData(deck_id)
            if index < 0:
                # Keep the choice visible instead of silently widening it to all decks.
                self.deck_combo.addItem(_DELETED_DECK, deck_id)
                index = self.deck_combo.count() - 1
            self.deck_combo.setCurrentIndex(index)
        for key, combo in self.field_combos.items():
            combo.setCurrentText(profile.get(key) or _NONE)
        self.language_box.set_code(profile.get("gender_language") or dictionary.DEFAULT_LANGUAGE)
        self.audio_language_box.set_code(profile.get("audio_language") or "")
        self.translation_language_box.set_code(profile.get("translation_language") or "en")
        self.path_edit.setText(profile["frequency_list_path"])

    def _reload_fields(self, note_type_name: str) -> None:
        notetype = mw.col.models.by_name(note_type_name) if note_type_name else None
        names = mw.col.models.field_names(notetype) if notetype else []
        for key, combo in self.field_combos.items():
            combo.clear()
            combo.addItems(names if key in _REQUIRED else [_NONE, *names])
            suggested = [name for usual in _FIELDS[key] for name in names if name.lower() == usual.lower()]
            if suggested:
                combo.setCurrentText(suggested[0])

    def _browse(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Select frequency list file", "", "Frequency lists (*.txt *.json);;All files (*)")
        if path:
            self.path_edit.setText(path)

    def _values(self) -> dict:
        """The profile as it is now in the window."""
        fields = {key: combo.currentText() for key, combo in self.field_combos.items()}
        language = self.language_box.code() or dictionary.DEFAULT_LANGUAGE
        return {
            "name": self.name_edit.text().strip(),
            "note_type": self.note_type_combo.currentText(),
            "deck_id": self.deck_combo.currentData(),
            **{key: "" if name == _NONE else name for key, name in fields.items()},
            "gender_language": language,
            "audio_language": self.audio_language_box.code() or language,
            "translation_language": self.translation_language_box.code(),
            "frequency_list_path": self.path_edit.text().strip(),
        }

    def _problem(self, profile: dict) -> Optional[Tuple[str, QWidget]]:
        """What has to be changed before the profile can be used, and where."""
        if not profile["note_type"]:
            return "Choose a Note Type.", self.note_type_combo
        if profile["frequency_field"] and not profile["frequency_list_path"]:
            return f"Choose a frequency list, or set Frequency to {_NONE}.", self.path_edit
        if profile["translation_field"] and not profile["sentence_field"]:
            return f"Choose the Sentence field to translate, or set Translation to {_NONE}.", self.field_combos["sentence_field"]
        if profile["translation_field"] and not profile["translation_language"]:
            return "Choose a language to translate into.", self.translation_language_box
        conflict = fetcher.field_conflict(profile)
        if conflict:
            return conflict, self._second_use(profile)
        if any(profiles.same_scope(profile, other) for other in self.others):
            return "Another profile already covers this Note Type and deck. Edit that one, or choose another deck.", self.deck_combo
        return None

    def _second_use(self, profile: dict) -> QWidget:
        """The box that chooses a field another box already uses."""
        seen = set()
        for key in _FIELDS:
            if profile[key] and profile[key] in seen:
                return self.field_combos[key]
            seen.add(profile[key])
        return self.field_combos["word_field"]

    def _accept(self) -> None:
        profile = self._values()
        problem = self._problem(profile)
        if problem:
            text, widget = problem
            self.problem_label.setText(text)
            self.form_area.ensureWidgetVisible(widget)
            widget.setFocus()
            return
        self.result_profile = profile
        self.accept()


class _KeyEdit(QWidget):
    """An API key, hidden until asked to show it."""

    def __init__(self, key: str, service: str):
        super().__init__()
        self.edit = QLineEdit(key)
        self.edit.setAccessibleName(f"{service} API key")
        self.edit.setPlaceholderText("no key yet")
        show = QPushButton("Show")
        show.setCheckable(True)
        show.setAutoDefault(False)
        show.setAccessibleName(f"Show the {service} API key")
        show.toggled.connect(self._set_shown)
        self._set_shown(False)
        layout = QHBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.edit, 1)
        layout.addWidget(show)
        self.setLayout(layout)
        self.setFocusProxy(self.edit)

    def _set_shown(self, shown: bool) -> None:
        self.edit.setEchoMode(QLineEdit.EchoMode.Normal if shown else QLineEdit.EchoMode.Password)

    def key(self) -> str:
        return self.edit.text().strip()


class SettingsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent or mw)
        self.setWindowTitle("Wordwise Settings")
        self.setMinimumWidth(560)

        self.cfg = config_schema.get_config()
        self.key_edits = {
            f"{service.lower()}_api_key": _KeyEdit(self.cfg[f"{service.lower()}_api_key"], service)
            for service in ("Pexels", "Pixabay", "Forvo", "DeepL")
        }

        self.tabs = QTabWidget()
        self.tabs.addTab(self._profiles_tab(), "Profiles")
        self.tabs.addTab(self._keys_tab(), "Service keys")

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout()
        layout.addWidget(self.tabs)
        layout.addWidget(buttons)
        self.setLayout(layout)

        for edit in self.key_edits.values():
            edit.edit.textChanged.connect(self._show_missing_keys)
        self._reload_profile_list()

    def _profiles_tab(self) -> QWidget:
        self.profile_list = ProfileList()
        self.profile_list.itemDoubleClicked.connect(lambda _: self._edit_profile())
        self.profile_list.currentRowChanged.connect(self._on_row_changed)

        self.add_btn = QPushButton("Add…")
        self.edit_btn = QPushButton("Edit…")
        self.remove_btn = QPushButton("Remove")
        self.add_btn.clicked.connect(self._add_profile)
        self.edit_btn.clicked.connect(self._edit_profile)
        self.remove_btn.clicked.connect(self._remove_profile)
        list_buttons = QHBoxLayout()
        for button in (self.add_btn, self.edit_btn, self.remove_btn):
            button.setAutoDefault(False)
            list_buttons.addWidget(button)
        list_buttons.addStretch()

        self.missing_label = _note()
        self.missing_label.setOpenExternalLinks(False)
        self.missing_label.linkActivated.connect(lambda _: self._go_to_missing_key())

        self.overwrite_checkbox = QCheckBox("Overwrite existing field content when fetching")
        self.overwrite_checkbox.setChecked(self.cfg.get("overwrite_existing", False))
        self.auto_fill_checkbox = QCheckBox("Fill missing fields automatically once a day, while Anki is open")
        self.auto_fill_checkbox.setChecked(self.cfg["auto_fill"])
        self.auto_sort_checkbox = QCheckBox("Then sort new cards by frequency, most common words first")
        self.auto_sort_checkbox.setChecked(self.cfg["auto_sort"])
        self.auto_sort_checkbox.setEnabled(self.cfg["auto_fill"])
        self.auto_fill_checkbox.toggled.connect(self.auto_sort_checkbox.setEnabled)
        # When a card was changed on two devices, Anki keeps the later change as a whole.
        self.auto_sort_warning = _warning(
            "Do you also study on another device? Then always sync it before you open Anki here. "
            "Otherwise, new cards you studied there can become new again."
        )
        for checkbox in (self.auto_fill_checkbox, self.auto_sort_checkbox):
            checkbox.toggled.connect(self._show_sort_warning)
        self._show_sort_warning()
        auto_sort_rows = QVBoxLayout()
        auto_sort_rows.setContentsMargins(20, 0, 0, 0)
        auto_sort_rows.addWidget(self.auto_sort_checkbox)
        auto_sort_rows.addWidget(self.auto_sort_warning)

        layout = QVBoxLayout()
        layout.addWidget(self.profile_list, 1)
        layout.addLayout(list_buttons)
        layout.addWidget(self.missing_label)
        layout.addSpacing(8)
        layout.addWidget(self.auto_fill_checkbox)
        layout.addLayout(auto_sort_rows)
        layout.addWidget(self.overwrite_checkbox)
        tab = QWidget()
        tab.setLayout(layout)
        return tab

    def _keys_tab(self) -> QWidget:
        labels = {}
        for service in ("Pexels", "Pixabay", "Forvo", "DeepL"):
            labels[service] = QLabel(f"{service}:")
            labels[service].setMinimumWidth(self.fontMetrics().horizontalAdvance("Pixabay:") + 4)
        layout = QVBoxLayout()
        # The providers' API terms ask for the links to their sites.
        layout.addWidget(
            _group(
                "Images",
                (labels["Pexels"], self.key_edits["pexels_api_key"]),
                (labels["Pixabay"], self.key_edits["pixabay_api_key"]),
                _note(
                    '<a href="https://pixabay.com/api/docs/">Get a free key from Pixabay</a>. One key is enough.<br>'
                    '<a href="https://www.pexels.com/api/">Pexels</a> has paused new keys (December 2026). '
                    "If you have one, Pexels is asked first.<br>"
                    '<a href="https://www.pexels.com/">Photos provided by Pexels</a>, '
                    '<a href="https://pixabay.com/">images from Pixabay</a>.'
                ),
            )
        )
        layout.addWidget(
            _group(
                "Pronunciations",
                (labels["Forvo"], self.key_edits["forvo_api_key"]),
                _note(
                    '<a href="https://api.forvo.com/plans-and-pricing/">Get a key from Forvo</a>. '
                    '<a href="https://forvo.com/">Pronunciations by Forvo</a>.'
                ),
            )
        )
        layout.addWidget(
            _group(
                "Translations of sentences",
                (labels["DeepL"], self.key_edits["deepl_api_key"]),
                _note(
                    '<a href="https://www.deepl.com/pro-api">Get a key from DeepL</a>. '
                    "On its free plan, DeepL may store your sentences."
                ),
            )
        )
        layout.addWidget(_note("Gender, IPA and irregular forms come from Wiktionary and need no key."))
        layout.addStretch()
        tab = QWidget()
        tab.setLayout(layout)
        return tab

    def _reload_profile_list(self, select: int = 0) -> None:
        self.profile_list.clear()
        for profile in self.cfg["profiles"]:
            self.profile_list.add_profile(
                profiles.title(profile),
                _where(profile),
                profiles.fills(profile),
                profile.get("gender_language") or dictionary.DEFAULT_LANGUAGE,
                bool(profile.get("gender_field")),
            )
        self.profile_list.setCurrentRow(min(select, self.profile_list.count() - 1))
        self._on_row_changed(self.profile_list.currentRow())
        self._show_missing_keys()

    def _on_row_changed(self, row: int) -> None:
        self.edit_btn.setEnabled(row >= 0)
        self.remove_btn.setEnabled(row >= 0)

    def _show_sort_warning(self, *_) -> None:
        sorts = self.auto_fill_checkbox.isChecked() and self.auto_sort_checkbox.isChecked()
        self.auto_sort_warning.setVisible(sorts)

    def _missing_keys(self) -> Dict[str, List[str]]:
        entered = {name: edit.key() for name, edit in self.key_edits.items()}
        return services.missing_keys(self.cfg["profiles"], entered)

    def _show_missing_keys(self, *_) -> None:
        text = services.describe_missing(self._missing_keys())
        self.missing_label.setText(f'{text} <a href="#keys">Go to service keys</a>' if text else "")
        self.missing_label.setVisible(bool(text))

    def _go_to_missing_key(self) -> None:
        self.tabs.setCurrentIndex(1)
        for service in self._missing_keys():
            self.key_edits[f"{service}_api_key"].setFocus()
            break

    def _add_profile(self) -> None:
        dlg = ProfileEditDialog(self, others=self.cfg["profiles"])
        if dlg.exec():
            self.cfg["profiles"].append(dlg.result_profile)
            self._reload_profile_list(len(self.cfg["profiles"]) - 1)

    def _edit_profile(self) -> None:
        row = self.profile_list.currentRow()
        if row < 0:
            return
        others = [p for i, p in enumerate(self.cfg["profiles"]) if i != row]
        dlg = ProfileEditDialog(self, self.cfg["profiles"][row], others)
        if dlg.exec():
            self.cfg["profiles"][row] = dlg.result_profile
            self._reload_profile_list(row)

    def _remove_profile(self) -> None:
        row = self.profile_list.currentRow()
        if row < 0:
            return
        del self.cfg["profiles"][row]
        self._reload_profile_list(row)

    def _save(self) -> None:
        for name, edit in self.key_edits.items():
            self.cfg[name] = edit.key()
        self.cfg["overwrite_existing"] = self.overwrite_checkbox.isChecked()
        self.cfg["auto_fill"] = self.auto_fill_checkbox.isChecked()
        self.cfg["auto_sort"] = self.auto_sort_checkbox.isChecked()
        config_schema.write_config(self.cfg)
        self.accept()


def open_settings_dialog() -> None:
    SettingsDialog(mw).exec()
