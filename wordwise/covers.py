"""The example card and the profile list, in the look of the "Vocabulary Covers" note type.

The colours, patterns and typefaces are those of _NOTE TEMPLATE/3-styling.txt.
"""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path
from typing import Dict, List, NamedTuple, Optional, Tuple

from aqt.qt import (
    QColor,
    QEvent,
    QFont,
    QFontDatabase,
    QFontInfo,
    QFontMetricsF,
    QListWidget,
    QPainter,
    QPainterPath,
    QPalette,
    QPen,
    QPixmap,
    QPointF,
    QRectF,
    QSize,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    Qt,
    QTextLayout,
    QTextOption,
    QToolTip,
    QWidget,
    pyqtSignal,
)
from aqt.theme import theme_manager

from . import dictionary, examples, languages

# ---------- Covers ----------


class _Pattern(NamedTuple):
    width: int
    height: int
    # SVG paths, with only M, L, Q, C and V in them.
    filled: str = ""
    drawn: str = ""
    pen: float = 1.6


class _Cover(NamedTuple):
    # Each for the light and the dark theme.
    color: Tuple[str, str]
    ink: Tuple[str, str]
    pattern: _Pattern


# Also for words without a gender, since this one doesn't stand for any.
_PLAIN = _Cover(
    ("#c9922e", "#664716"),
    ("#8a5f12", "#d9a441"),
    _Pattern(
        48,
        48,
        "M24 24Q18.2 6.8 1 1Q6.8 18.2 24 24M24 24Q41.2 18.2 47 1Q29.8 6.8 24 24"
        "M24 24Q6.8 29.8 1 47Q18.2 41.2 24 24M24 24Q29.8 41.2 47 47Q41.2 29.8 24 24",
    ),
)
_COVERS = {
    "masculine": _Cover(
        ("#3e5c76", "#273c4e"),
        ("#3e5c76", "#a3c0da"),
        _Pattern(
            72,
            48,
            drawn="M11 -30L18 -44L25 -30M7 -20L18 -34L29 -20M3 -10L18 -24L33 -10M11 18L18 4L25 18M7 28L18 14L29 28"
            "M3 38L18 24L33 38M11 66L18 52L25 66M7 76L18 62L29 76M3 86L18 72L33 86M47 -6L54 -20L61 -6M43 4L54 -10L65 4"
            "M39 14L54 0L69 14M47 42L54 28L61 42M43 52L54 38L65 52M39 62L54 48L69 62",
            pen=3.2,
        ),
    ),
    "feminine": _Cover(
        ("#9c3d54", "#622535"),
        ("#9c3d54", "#eda5b6"),
        _Pattern(
            80,
            60,
            "M20 30C5 28 7 13 8 8L14 15L20 6L26 15L32 8C33 13 35 28 20 30M20 52Q17.8 41.7 9 36Q11.2 46.3 20 52"
            "M20 52Q28.8 46.3 31 36Q22.2 41.7 20 52M60 0C45 -2 47 -17 48 -22L54 -15L60 -24L66 -15L72 -22C73 -17 75 -2 60 0"
            "M60 22Q57.8 11.7 49 6Q51.2 16.3 60 22M60 22Q68.8 16.3 71 6Q62.2 11.7 60 22"
            "M60 60C45 58 47 43 48 38L54 45L60 36L66 45L72 38C73 43 75 58 60 60M60 82Q57.8 71.7 49 66Q51.2 76.3 60 82"
            "M60 82Q68.8 76.3 71 66Q62.2 71.7 60 82",
            "M20 30V54M60 0V24M60 60V84",
        ),
    ),
    "neuter": _Cover(
        ("#5b7553", "#384a32"),
        ("#4c6545", "#b1cca7"),
        _Pattern(
            72,
            36,
            "M18 30Q15.5 18.5 5 13Q7.5 24.5 18 30M18 30Q28.5 24.5 31 13Q20.5 18.5 18 30M54 12Q51.5 0.5 41 -5Q43.5 6.5 54 12"
            "M54 12Q64.5 6.5 67 -5Q56.5 0.5 54 12M54 48Q51.5 36.5 41 31Q43.5 42.5 54 48M54 48Q64.5 42.5 67 31Q56.5 36.5 54 48",
            "M18 0V36M54 0V36",
        ),
    ),
}
_PATTERN_STRENGTH = (0.2, 0.1)

_PAPER = ("#fcfbf9", "#23201e")
_INK = ("#262220", "#ece7e0")
_SOFT = ("#6b635c", "#a89f96")
_LINE = ("#dcd6ce", "#45403b")


def _themed(colors: Tuple[str, str], opacity: float = 1) -> QColor:
    color = QColor(colors[1 if theme_manager.night_mode else 0])
    color.setAlphaF(opacity)
    return color


def _path(svg: str) -> QPainterPath:
    path = QPainterPath()
    for command, numbers in re.findall(r"([MLQCV])([^MLQCV]*)", svg):
        n = [float(number) for number in re.findall(r"-?[\d.]+", numbers)]
        if command == "V":
            path.lineTo(path.currentPosition().x(), n[0])
            continue
        points = [QPointF(x, y) for x, y in zip(n[::2], n[1::2])]
        draw = {"M": path.moveTo, "L": path.lineTo, "Q": path.quadTo, "C": path.cubicTo}[command]
        draw(*points)
    return path


_tiles: Dict[tuple, QPixmap] = {}


def _tile(pattern: _Pattern, scale: float, ratio: float) -> QPixmap:
    if (pattern, scale, ratio) not in _tiles:
        pixmap = QPixmap(round(pattern.width * scale * ratio), round(pattern.height * scale * ratio))
        pixmap.setDevicePixelRatio(ratio)
        pixmap.fill(QColor(0, 0, 0, 0))
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.scale(scale, scale)
        painter.fillPath(_path(pattern.filled), QColor("white"))
        painter.strokePath(_path(pattern.drawn), QPen(QColor("white"), pattern.pen))
        painter.end()
        _tiles[pattern, scale, ratio] = pixmap
    return _tiles[pattern, scale, ratio]


def _paint_cover(painter: QPainter, area: QRectF, cover: _Cover, scale: float = 1) -> None:
    painter.fillRect(area, _themed(cover.color))
    painter.save()
    painter.setOpacity(_PATTERN_STRENGTH[1 if theme_manager.night_mode else 0])
    painter.drawTiledPixmap(area, _tile(cover.pattern, scale, painter.device().devicePixelRatioF()))
    painter.restore()


def _paint_book(painter: QPainter, area: QRectF, cover: _Cover, letter: str) -> None:
    """A small book with the letter on its label."""
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    outline = QPainterPath()
    outline.addRoundedRect(area, 3, 3)
    painter.setClipPath(outline)
    _paint_cover(painter, area, cover, 0.4)
    label = QRectF(0, 0, area.width() * 0.7, area.height() * 0.5)
    label.moveCenter(area.center())
    painter.fillRect(label, _themed(_PAPER))
    painter.setPen(_themed(cover.ink))
    painter.setFont(_word_font(label.height() * 0.78))
    painter.drawText(label, Qt.AlignmentFlag.AlignCenter, letter)
    painter.restore()


# ---------- Typefaces ----------

# The first of these that is installed. They have too many letters to come with the add-on.
_SCRIPTS = {
    "ja": ("Noto Serif JP", "Noto Serif CJK JP", "Hiragino Mincho ProN", "Yu Mincho", "Yu Gothic Medium", "Yu Gothic"),
    "zh": ("Noto Serif SC", "Noto Serif CJK SC", "Source Han Serif SC", "Songti SC", "STSong", "Microsoft YaHei"),
    "ko": ("Noto Serif KR", "Noto Serif CJK KR", "Nanum Myeongjo", "AppleMyungjo", "Malgun Gothic"),
    "ar": ("Noto Naskh Arabic", "Amiri", "Scheherazade New", "Sakkal Majalla", "Geeza Pro", "Traditional Arabic"),
}
_fonts_loaded = False


def _font(family: str, pixels: float, language: str) -> QFont:
    global _fonts_loaded
    if not _fonts_loaded:
        for file in (Path(__file__).parent / "fonts").glob("*.ttf"):
            QFontDatabase.addApplicationFont(str(file))
        _fonts_loaded = True
    font = QFont()
    font.setFamilies([family, "Vocab Greek", *_SCRIPTS.get(languages.base(language), ()), "Georgia", "Noto Serif"])
    font.setPixelSize(max(round(pixels), 1))
    return font


def _word_font(pixels: float, language: str = "") -> QFont:
    font = _font("Vocab Word", pixels, language)
    font.setWeight(QFont.Weight.DemiBold)
    return font


def _text_font(pixels: float, language: str = "") -> QFont:
    return _font("Vocab Text", pixels, language)


def _starts_from_right(text: str) -> bool:
    return next((unicodedata.bidirectional(c) in ("R", "AL") for c in text if c.isalpha()), False)


# ---------- Example card ----------

_READ = ("word_field", "sentence_field", "image_search_field")


class ExampleCard(QWidget):
    """A card as a profile would fill it. Parts can be pointed out, and clicked."""

    clicked = pyqtSignal(str)

    def __init__(self) -> None:
        super().__init__()
        self._profile: dict = {}
        self._content: Dict[str, str] = {}
        self._pointed_out = ""
        self._parts: List[Tuple[str, QRectF]] = []
        self.setFixedWidth(round(self._size() * 24))
        self.setMouseTracking(True)
        self.setAccessibleName("Example card")

    def show_profile(self, profile: dict) -> None:
        self._profile = profile
        self._content = examples.content(profile)
        self.setAccessibleDescription(". ".join(self._content.values()).replace("*", ""))
        self.update()

    def point_out(self, key: str) -> None:
        self._pointed_out = key
        self.update()

    def _size(self) -> float:
        """The text size everything else follows, a bit above that of the window."""
        return QFontInfo(self.font()).pixelSize() * 1.22

    def _language(self) -> str:
        return self._profile.get("gender_language") or dictionary.DEFAULT_LANGUAGE

    # Mouse

    def _part_at(self, position) -> str:
        return next((key for key, area in reversed(self._parts) if area.contains(QPointF(position))), "")

    def mousePressEvent(self, event) -> None:
        key = self._part_at(event.pos())
        if key:
            self.clicked.emit(key)

    def mouseMoveEvent(self, event) -> None:
        over_part = bool(self._part_at(event.pos()))
        self.setCursor(Qt.CursorShape.PointingHandCursor if over_part else Qt.CursorShape.ArrowCursor)

    def event(self, event) -> bool:
        if event.type() == QEvent.Type.ToolTip:
            key = self._part_at(event.pos())
            action = "Read from" if key in _READ else "Goes into"
            text = f"{action} the field “{self._profile.get(key)}”" if key else ""
            QToolTip.showText(event.globalPos(), text, self)
            return True
        return super().event(event)

    # Painting

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        cover = _COVERS.get(self._content.get("gender_field", ""), _PLAIN)
        _paint_cover(painter, QRectF(self.rect()), cover)

        size = self._size()
        margin = size * 1.5
        room = self.height() - 2 * margin
        width = self.width() - 2 * margin
        # Measure first. The photo gets smaller where the window is low.
        photo = size * 7
        height = _CardPainter(None, self, cover, width, photo).paint(0, 0)
        if height > room:
            photo = max(photo - (height - room), size * 2)
            height = _CardPainter(None, self, cover, width, photo).paint(0, 0)
        top = max((self.height() - height) / 2, margin / 2)
        label = QRectF(margin, top, width, height)

        for spread, opacity in ((3, 0.08), (2, 0.1), (1, 0.14)):
            shadow = QPainterPath()
            shadow.addRoundedRect(label.adjusted(-spread, 0, spread, spread * 2), 5, 5)
            painter.fillPath(shadow, QColor(0, 0, 0, round(255 * opacity)))
        paper = QPainterPath()
        paper.addRoundedRect(label, 4, 4)
        painter.fillPath(paper, _themed(_PAPER))
        painter.setPen(QPen(_themed(_LINE), 1))
        painter.drawRect(label.adjusted(6.5, 6.5, -6.5, -6.5))

        card = _CardPainter(painter, self, cover, width, photo)
        card.paint(label.x(), label.y())
        self._parts = card.parts
        painter.end()


class _CardPainter:
    """Puts the parts below each other. Without a painter, it only measures."""

    def __init__(self, painter: Optional[QPainter], card: ExampleCard, cover: _Cover, width: float, photo: float):
        self.parts: List[Tuple[str, QRectF]] = []
        self._painter = painter
        self._content = card._content
        self._language = card._language()
        self._pointed_out = card._pointed_out
        self._size = card._size()
        self._cover = cover
        self._width = width
        self._photo = photo
        self._padding = self._size * 1.4
        self._left = self._top = self._y = 0.0

    def paint(self, x: float, y: float) -> float:
        """Returns the height."""
        size, show = self._size, self._content.get
        self._left, self._top = x, y
        self._y = y + size * 1.25
        in_script = 1.25 if languages.base(self._language) == "ar" else 1

        self._text("", f"Example in {languages.get(self._language).name}", _text_font(size * 0.85), _SOFT)
        if show("sentence_field"):
            self._gap(0.5)
            before, word, after = examples.split_sentence(show("sentence_field"))
            font = _text_font(size * 1.15 * in_script, self._language)
            self._text("sentence_field", before + word + after, font, _INK, underline=(len(before), len(word)))
        self._gap(0.75)
        ink = self._cover.ink if show("gender_field") else _INK
        self._text("word_field", show("word_field", ""), _word_font(size * 2.3, self._language), ink)
        self._sounds(show("ipa_field", ""), bool(show("audio_field")))

        self._gap(0.9)
        self._band(show("gender_field", ""))
        if show("image_search_field"):
            self._gap(0.8)
            self._text("image_search_field", show("image_search_field"), _text_font(size * 1.15), _INK)
        if show("translation_field"):
            self._gap(0.4)
            font = _text_font(size)
            font.setItalic(True)
            self._text("translation_field", show("translation_field"), font, self._cover.ink)
        if show("image_field"):
            self._gap(0.8)
            self._photograph(show("image_field"))
        self._forms([(key, show(key)) for key in examples.FORMS_KEYS if show(key)])
        if show("frequency_field"):
            self._gap(0.6)
            rank = show("frequency_field")
            self._text("frequency_field", f"Frequency {rank}" if rank.isdigit() else rank, _text_font(size * 0.9), _SOFT)
        self._gap(1.35)
        return self._y - y

    def _gap(self, sizes: float) -> None:
        self._y += self._size * sizes

    def _add_part(self, key: str, area: QRectF) -> None:
        if not key:
            return
        area = area.adjusted(-7, -2, 7, 2)
        self.parts.append((key, area))
        if self._painter and key == self._pointed_out:
            marker = QPainterPath()
            marker.addRoundedRect(area, 4, 4)
            self._painter.fillPath(marker, _themed(self._cover.ink, 0.14))
            self._painter.strokePath(marker, QPen(_themed(self._cover.ink), 1.5))

    def _lay_out(self, text: str, font: QFont, width: float) -> Tuple[QTextLayout, float, float]:
        """The layout, its height and the width of its longest line."""
        layout = QTextLayout(text, font)
        option = QTextOption(Qt.AlignmentFlag.AlignHCenter)
        option.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
        # Otherwise the full stop of an Arabic sentence ends up in front of it.
        option.setTextDirection(Qt.LayoutDirection.RightToLeft if _starts_from_right(text) else Qt.LayoutDirection.LeftToRight)
        layout.setTextOption(option)
        layout.beginLayout()
        height = longest = 0.0
        while True:
            line = layout.createLine()
            if not line.isValid():
                break
            line.setLineWidth(width)
            line.setPosition(QPointF(0, height))
            height += line.height() * 1.12
            longest = max(longest, line.naturalTextWidth())
        layout.endLayout()
        return layout, height, longest

    def _text(self, key: str, text: str, font: QFont, colors, underline: Tuple[int, int] = (0, 0)) -> None:
        width = self._width - 2 * self._padding
        layout, height, longest = self._lay_out(text, font, width)
        # Lines of about the same length look better than a last one with a single word.
        if layout.lineCount() > 1:
            narrowest, widest = width / 2, width
            while widest - narrowest > 4:
                middle = (narrowest + widest) / 2
                if self._lay_out(text, font, middle)[0].lineCount() > layout.lineCount():
                    narrowest = middle
                else:
                    widest = middle
            layout, height, longest = self._lay_out(text, font, widest)
            width = widest
        left = self._left + (self._width - width) / 2
        self._add_part(key, QRectF(left + (width - longest) / 2, self._y, longest, height))
        if self._painter:
            start, length = underline
            for i in range(layout.lineCount() if length else 0):
                line = layout.lineAt(i)
                first = max(start, line.textStart())
                last = min(start + length, line.textStart() + line.textLength())
                if first >= last:
                    continue
                ends = sorted(position[0] if isinstance(position, tuple) else position for position in map(line.cursorToX, (first, last)))
                y = self._y + line.y() + line.ascent() + self._size * 0.28
                self._painter.fillRect(QRectF(left + ends[0], y, ends[1] - ends[0], self._size * 0.13), _themed(self._cover.ink))
            self._painter.setPen(_themed(colors))
            layout.draw(self._painter, QPointF(left, self._y))
        self._y += height

    def _sounds(self, ipa: str, recording: bool) -> None:
        if not ipa and not recording:
            return
        self._gap(0.35)
        size = self._size
        font = _text_font(size * 1.1, self._language)
        text_width = QFontMetricsF(font).horizontalAdvance(ipa) if ipa else 0
        button = size * 1.6 if recording else 0
        gap = size * 0.7 if ipa and recording else 0
        height = max(QFontMetricsF(font).height() if ipa else 0, button)
        x = self._left + (self._width - text_width - gap - button) / 2
        if ipa:
            area = QRectF(x, self._y, text_width, height)
            self._add_part("ipa_field", area)
            if self._painter:
                self._painter.setFont(font)
                self._painter.setPen(_themed(_SOFT))
                self._painter.drawText(area.adjusted(-4, 0, 4, 0), Qt.AlignmentFlag.AlignCenter, ipa)
        if recording:
            circle = QRectF(x + text_width + gap, self._y + (height - button) / 2, button, button)
            self._add_part("audio_field", circle)
            if self._painter:
                disc, triangle = QPainterPath(), QPainterPath()
                disc.addEllipse(circle)
                center, third = circle.center(), button / 4.2
                triangle.moveTo(center.x() - third * 0.7, center.y() - third)
                triangle.lineTo(center.x() + third * 1.1, center.y())
                triangle.lineTo(center.x() - third * 0.7, center.y() + third)
                triangle.closeSubpath()
                self._painter.fillPath(disc, _themed(self._cover.ink))
                self._painter.fillPath(triangle, _themed(_PAPER))
        self._y += height

    def _band(self, gender: str) -> None:
        font = _text_font(self._size * 0.95)
        height = QFontMetricsF(font).height() * 1.25 if gender else self._size * 0.45
        area = QRectF(self._left, self._y, self._width, height)
        if self._painter:
            self._painter.fillRect(area, _themed(self._cover.color))
            if gender:
                self._painter.setPen(QColor("white"))
                self._painter.setFont(font)
                self._painter.drawText(area, Qt.AlignmentFlag.AlignCenter, gender)
        if gender:
            self.parts.append(("gender_field", area))
            if self._painter and self._pointed_out == "gender_field":
                self._painter.setPen(QPen(QColor("white"), 1.5))
                self._painter.drawRoundedRect(area.adjusted(10, 3, -10, -3), 4, 4)
        self._y += height

    def _photograph(self, caption: str) -> None:
        """A landscape that stands for any photo. The caption says what is searched for."""
        area = QRectF(self._left + self._padding, self._y, self._width - 2 * self._padding, self._photo)
        self._add_part("image_field", area.adjusted(0, 0, 0, self._size * 1.6))
        if self._painter:
            self._painter.save()
            frame = QPainterPath()
            frame.addRoundedRect(area, 3, 3)
            self._painter.setClipPath(frame)
            self._painter.fillRect(area, _themed(self._cover.color))
            w, h = area.width(), area.height()
            at = lambda x, y: QPointF(area.x() + w * x, area.y() + h * y)  # noqa: E731
            sun, far, near = QPainterPath(), QPainterPath(), QPainterPath()
            sun.addEllipse(at(0.72, 0.34), h * 0.13, h * 0.13)
            far.moveTo(at(0, 0.75))
            far.cubicTo(at(0.2, 0.3), at(0.35, 0.35), at(0.55, 0.8))
            far.cubicTo(at(0.7, 0.5), at(0.85, 0.5), at(1, 0.7))
            far.lineTo(at(1, 1))
            far.lineTo(at(0, 1))
            near.moveTo(at(0, 0.95))
            near.cubicTo(at(0.3, 0.65), at(0.7, 0.75), at(1, 0.9))
            near.lineTo(at(1, 1))
            near.lineTo(at(0, 1))
            self._painter.fillPath(sun, QColor(255, 255, 255, 215))
            self._painter.fillPath(far, QColor(255, 255, 255, 60))
            self._painter.fillPath(near, QColor(255, 255, 255, 110))
            self._painter.restore()
        self._y += self._photo
        self._gap(0.2)
        self._text("", caption, _text_font(self._size * 0.9), _SOFT)

    def _forms(self, forms: List[Tuple[str, str]]) -> None:
        if not forms:
            return
        self._gap(0.7)
        font = _word_font(self._size * 1.25, self._language)
        metrics = QFontMetricsF(font)
        widths = [metrics.horizontalAdvance(form) for _, form in forms]
        gap = self._size * 1.3
        # Above each other if they don't fit side by side.
        if sum(widths) + gap * (len(forms) - 1) > self._width - 2 * self._padding:
            for key, form in forms:
                self._text(key, form, font, _INK)
            return
        x = self._left + (self._width - sum(widths) - gap * (len(forms) - 1)) / 2
        for (key, form), width in zip(forms, widths):
            area = QRectF(x, self._y, width, metrics.height())
            self._add_part(key, area)
            if self._painter:
                self._painter.setFont(font)
                self._painter.setPen(_themed(_INK))
                self._painter.drawText(area.adjusted(-4, 0, 4, 0), Qt.AlignmentFlag.AlignCenter, form)
            x += width + gap
        self._y += metrics.height()


# ---------- Profile list ----------


class _Row(NamedTuple):
    """What the list shows of a profile."""

    title: str
    details: str
    fills: str
    language: str
    gender: str


_ROW_ROLE = Qt.ItemDataRole.UserRole + 1


class _RowPainter(QStyledItemDelegate):
    def _pixels(self, option) -> int:
        return QFontInfo(option.font).pixelSize()

    def sizeHint(self, option, index) -> QSize:
        return QSize(0, round(self._pixels(option) * 6.2))

    def paint(self, painter, option, index) -> None:
        row: _Row = index.data(_ROW_ROLE)
        background = QStyleOptionViewItem(option)
        self.initStyleOption(background, index)
        background.text = ""
        style = option.widget.style()
        style.drawControl(QStyle.ControlElement.CE_ItemViewItem, background, painter, option.widget)

        pixels = self._pixels(option)
        area = QRectF(option.rect).adjusted(pixels * 0.7, pixels * 0.6, -pixels * 0.7, -pixels * 0.6)
        book = QRectF(area.x(), area.y(), area.height() * 0.78, area.height())
        _paint_book(painter, book, _COVERS.get(row.gender, _PLAIN), examples.get(row.language).letter)

        painter.save()
        selected = bool(option.state & QStyle.StateFlag.State_Selected)
        role = QPalette.ColorRole.HighlightedText if selected else QPalette.ColorRole.Text
        painter.setPen(option.palette.color(role))
        text = area.adjusted(book.width() + pixels, 0, 0, 0)
        lines = (
            (row.title, _word_font(pixels * 1.6, row.language), 0.42),
            (row.details, option.font, 0.29),
            (row.fills, option.font, 0.29),
        )
        for line, font, share in lines:
            place = QRectF(text.x(), text.y(), text.width(), area.height() * share)
            painter.setFont(font)
            shown = QFontMetricsF(font).elidedText(line, Qt.TextElideMode.ElideMiddle, place.width())
            painter.drawText(place, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, shown)
            text.setTop(place.bottom())
        painter.restore()


class ProfileList(QListWidget):
    """The profiles as a shelf of books, each with the cover its example card has."""

    def __init__(self) -> None:
        super().__init__()
        self.setItemDelegate(_RowPainter(self))
        self.setAccessibleName("Profiles")
        pixels = QFontInfo(self.font()).pixelSize()
        self.setMinimumHeight(round(pixels * 6.2 * 2.6))
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

    def add_profile(self, title: str, details: str, fills: str, language: str, has_gender: bool) -> None:
        gender = examples.get(language).gender if has_gender else ""
        # The text is what screen readers and typing a letter use.
        self.addItem(f"{title}. {details}. {fills}")
        self.item(self.count() - 1).setData(_ROW_ROLE, _Row(title, details, fills, language, gender))

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        if self.count():
            return
        painter = QPainter(self.viewport())
        pixels = QFontInfo(self.font()).pixelSize()
        area = QRectF(self.viewport().rect())
        width, height, gap = pixels * 3, pixels * 3.8, pixels * 0.6
        x = area.center().x() - 2 * width - 1.5 * gap
        y = area.center().y() - pixels * 4.6
        for cover, letter in ((_PLAIN, "あ"), (_COVERS["masculine"], "ß"), (_COVERS["feminine"], "ñ"), (_COVERS["neuter"], "ω")):
            _paint_book(painter, QRectF(x, y, width, height), cover, letter)
            x += width + gap
        painter.setPen(self.palette().color(QPalette.ColorRole.Text))
        painter.setFont(_word_font(pixels * 1.6))
        line = QRectF(area.x(), y + height + pixels * 0.8, area.width(), pixels * 2.2)
        painter.drawText(line, Qt.AlignmentFlag.AlignCenter, "No profiles yet")
        painter.setFont(self.font())
        line.translate(0, pixels * 2)
        painter.drawText(line, Qt.AlignmentFlag.AlignCenter, "Add one to choose which fields Wordwise reads and fills.")
        painter.end()
