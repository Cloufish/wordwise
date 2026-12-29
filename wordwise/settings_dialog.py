"""Tools > Wordwise Settings... dialog: image provider keys + per-Note-Type profiles."""

from __future__ import annotations

from typing import Dict, List, Optional

from aqt import mw
from aqt.qt import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    Qt,
    QVBoxLayout,
)
from aqt.utils import showWarning

from . import config_schema, dictionary, fetcher, languages, profiles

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


def _profile_label(profile: dict) -> str:
    name = f'{profile["name"]}: ' if profile.get("name") else ""
    deck_id = profile.get("deck_id")
    deck = (mw.col.decks.name_if_exists(deck_id) or _DELETED_DECK) if deck_id else _ALL_DECKS
    language = profile.get("gender_language") or dictionary.DEFAULT_LANGUAGE
    filled = [field for target in fetcher.TARGETS for field in fetcher.target_fields(profile, target)]
    return f'{name}{profile["note_type"]} in {deck} [{language}]  ({profile["word_field"]} → {", ".join(filled)})'


def _label_with_link(html: str) -> QLabel:
    label = QLabel(html)
    label.setOpenExternalLinks(True)
    return label


def _row(*widgets) -> QHBoxLayout:
    """Side by side, with the first one the widest."""
    row = QHBoxLayout()
    for i, widget in enumerate(widgets):
        row.addWidget(widget, 1 if i else 2)
    return row


def _group(title: str, *rows, hint: str = "") -> QGroupBox:
    form = QFormLayout()
    form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
    for label, content in rows:
        form.addRow(label, content)
    if hint:
        note = QLabel(hint)
        note.setWordWrap(True)
        form.addRow(note)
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
        self.setMinimumWidth(560)
        self.profile = dict(profile) if profile else None
        self.others = others or []

        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("optional, e.g. German")

        self.note_type_combo = QComboBox()
        self.note_type_combo.addItems(sorted(mw.col.models.all_names()))
        self.note_type_combo.currentTextChanged.connect(self._reload_fields)

        self.deck_combo = QComboBox()
        self.deck_combo.addItem(_ALL_DECKS, None)
        for deck in mw.col.decks.all_names_and_ids(include_filtered=False):
            self.deck_combo.addItem(deck.name, deck.id)

        combos: Dict[str, QComboBox] = {key: QComboBox() for key in _FIELDS}
        self.field_combos = combos

        self.language_box = _LanguageBox(dictionary.DEFAULT_LANGUAGE)
        self.audio_language_box = _LanguageBox(placeholder="same as the words")
        self.translation_language_box = _LanguageBox("en")

        self.path_edit = QLineEdit()
        self.path_edit.setPlaceholderText("Hermit Dave .txt, or a .json array of words")
        browse_btn = QPushButton("Browse…")
        browse_btn.clicked.connect(self._browse)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout()
        layout.addWidget(
            _group(
                "Applies to",
                ("Profile name:", self.name_edit),
                ("Note Type:", self.note_type_combo),
                ("Deck and its sub-decks:", self.deck_combo),
            )
        )
        layout.addWidget(
            _group(
                "Fields to read",
                ("Word:", combos["word_field"]),
                ("Language of the words:", self.language_box),
                ("Definition:", combos["image_search_field"]),
                ("Sentence:", combos["sentence_field"]),
                hint="Images are searched with the first meaning in the definition, or else with the word. "
                'If the definition gives the word type, such as "(n.)" or "Verb", that is used too.',
            )
        )
        layout.addWidget(
            _group(
                "Fields to fill",
                ("Frequency:", combos["frequency_field"]),
                ("Frequency list file:", _row(self.path_edit, browse_btn)),
                ("Image:", combos["image_field"]),
                ("Gender:", combos["gender_field"]),
                ("IPA:", combos["ipa_field"]),
                (
                    "Irregular forms:",
                    _row(combos["forms_field_1"], combos["forms_field_2"], combos["forms_field_3"]),
                ),
                ("Pronunciation, Forvo language:", _row(combos["audio_field"], self.audio_language_box)),
                ("Translation of the sentence, into:", _row(combos["translation_field"], self.translation_language_box)),
                hint="The IPA field also gets pinyin for Chinese, kana for Japanese and the vowelled spelling for "
                "Arabic. Gender and irregular forms stay blank in languages that don't have them.",
            )
        )
        layout.addWidget(buttons)
        self.setLayout(layout)

        if self.profile:
            self._show(self.profile)
        else:
            self._reload_fields(self.note_type_combo.currentText())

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

    def _accept(self) -> None:
        if not self.note_type_combo.currentText():
            showWarning("Choose a Note Type.", parent=self)
            return
        fields = {key: combo.currentText() for key, combo in self.field_combos.items()}
        fields = {key: "" if name == _NONE else name for key, name in fields.items()}
        language = self.language_box.code() or dictionary.DEFAULT_LANGUAGE
        result_profile = {
            "name": self.name_edit.text().strip(),
            "note_type": self.note_type_combo.currentText(),
            "deck_id": self.deck_combo.currentData(),
            **fields,
            "gender_language": language,
            "audio_language": self.audio_language_box.code() or language,
            "translation_language": self.translation_language_box.code(),
            "frequency_list_path": self.path_edit.text().strip(),
        }
        if fields["frequency_field"] and not result_profile["frequency_list_path"]:
            showWarning(f"Choose a frequency list file, or set Frequency to {_NONE}.", parent=self)
            return
        if fields["translation_field"] and not fields["sentence_field"]:
            showWarning(f"Choose the Sentence field to translate, or set Translation to {_NONE}.", parent=self)
            return
        if fields["translation_field"] and not result_profile["translation_language"]:
            showWarning("Choose a language to translate into.", parent=self)
            return
        conflict = fetcher.field_conflict(result_profile)
        if conflict:
            showWarning(conflict, parent=self)
            return
        if any(profiles.same_scope(result_profile, other) for other in self.others):
            showWarning("Another profile already covers this Note Type and deck. Edit that one, or choose another deck.", parent=self)
            return
        self.result_profile = result_profile
        self.accept()


class SettingsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent or mw)
        self.setWindowTitle("Wordwise Settings")
        self.setMinimumWidth(480)

        self.cfg = config_schema.get_config()

        self.pexels_api_key_edit = QLineEdit(self.cfg["pexels_api_key"])
        self.pexels_api_key_edit.setEchoMode(QLineEdit.EchoMode.Password)

        self.pixabay_api_key_edit = QLineEdit(self.cfg["pixabay_api_key"])
        self.pixabay_api_key_edit.setEchoMode(QLineEdit.EchoMode.Password)

        self.forvo_api_key_edit = QLineEdit(self.cfg["forvo_api_key"])
        self.forvo_api_key_edit.setEchoMode(QLineEdit.EchoMode.Password)

        self.deepl_api_key_edit = QLineEdit(self.cfg["deepl_api_key"])
        self.deepl_api_key_edit.setEchoMode(QLineEdit.EchoMode.Password)

        self.overwrite_checkbox = QCheckBox("Overwrite existing field content when fetching")
        self.overwrite_checkbox.setChecked(self.cfg.get("overwrite_existing", False))

        self.auto_fill_checkbox = QCheckBox("Fill missing fields automatically once a day, while Anki is open")
        self.auto_fill_checkbox.setChecked(self.cfg["auto_fill"])

        self.auto_sort_checkbox = QCheckBox("Then sort new cards by frequency, most common words first")
        self.auto_sort_checkbox.setChecked(self.cfg["auto_sort"])
        self.auto_sort_checkbox.setEnabled(self.cfg["auto_fill"])
        self.auto_fill_checkbox.toggled.connect(self.auto_sort_checkbox.setEnabled)
        auto_sort_row = QHBoxLayout()
        auto_sort_row.addSpacing(20)
        auto_sort_row.addWidget(self.auto_sort_checkbox)

        self.profile_list = QListWidget()
        self._reload_profile_list()

        add_btn = QPushButton("Add…")
        edit_btn = QPushButton("Edit…")
        remove_btn = QPushButton("Remove")
        add_btn.clicked.connect(self._add_profile)
        edit_btn.clicked.connect(self._edit_profile)
        remove_btn.clicked.connect(self._remove_profile)

        profile_btn_row = QHBoxLayout()
        profile_btn_row.addWidget(add_btn)
        profile_btn_row.addWidget(edit_btn)
        profile_btn_row.addWidget(remove_btn)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout()
        # The providers' API terms ask for these links.
        layout.addWidget(
            _label_with_link(
                "Pexels API key (primary image source). "
                '<a href="https://www.pexels.com/">Photos provided by Pexels</a>'
            )
        )
        layout.addWidget(self.pexels_api_key_edit)
        layout.addWidget(
            _label_with_link(
                "Pixabay API key (fallback, used when Pexels finds nothing). "
                '<a href="https://pixabay.com/">Images from Pixabay</a>'
            )
        )
        layout.addWidget(self.pixabay_api_key_edit)
        layout.addWidget(
            _label_with_link('Forvo API key (optional). <a href="https://forvo.com/">Pronunciations by Forvo</a>')
        )
        layout.addWidget(self.forvo_api_key_edit)
        layout.addWidget(
            _label_with_link(
                'DeepL API key (optional). <a href="https://www.deepl.com/pro-api">DeepL</a> translates your sentences. '
                "On its free plan, it may store them."
            )
        )
        layout.addWidget(self.deepl_api_key_edit)
        layout.addWidget(self.overwrite_checkbox)
        layout.addWidget(self.auto_fill_checkbox)
        layout.addLayout(auto_sort_row)
        layout.addWidget(QLabel("Note Type profiles:"))
        layout.addWidget(self.profile_list)
        layout.addLayout(profile_btn_row)
        layout.addWidget(buttons)
        self.setLayout(layout)

    def _reload_profile_list(self) -> None:
        self.profile_list.clear()
        for profile in self.cfg["profiles"]:
            item = QListWidgetItem(_profile_label(profile))
            item.setData(Qt.ItemDataRole.UserRole, profile)
            self.profile_list.addItem(item)

    def _add_profile(self) -> None:
        dlg = ProfileEditDialog(self, others=self.cfg["profiles"])
        if dlg.exec():
            self.cfg["profiles"].append(dlg.result_profile)
            self._reload_profile_list()

    def _edit_profile(self) -> None:
        row = self.profile_list.currentRow()
        if row < 0:
            return
        others = [p for i, p in enumerate(self.cfg["profiles"]) if i != row]
        dlg = ProfileEditDialog(self, self.cfg["profiles"][row], others)
        if dlg.exec():
            self.cfg["profiles"][row] = dlg.result_profile
            self._reload_profile_list()

    def _remove_profile(self) -> None:
        row = self.profile_list.currentRow()
        if row < 0:
            return
        del self.cfg["profiles"][row]
        self._reload_profile_list()

    def _save(self) -> None:
        self.cfg["pexels_api_key"] = self.pexels_api_key_edit.text().strip()
        self.cfg["pixabay_api_key"] = self.pixabay_api_key_edit.text().strip()
        self.cfg["forvo_api_key"] = self.forvo_api_key_edit.text().strip()
        self.cfg["deepl_api_key"] = self.deepl_api_key_edit.text().strip()
        self.cfg["overwrite_existing"] = self.overwrite_checkbox.isChecked()
        self.cfg["auto_fill"] = self.auto_fill_checkbox.isChecked()
        self.cfg["auto_sort"] = self.auto_sort_checkbox.isChecked()
        config_schema.write_config(self.cfg)
        self.accept()


def open_settings_dialog() -> None:
    SettingsDialog(mw).exec()
