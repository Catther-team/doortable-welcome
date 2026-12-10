"""Widgets do painel. Todas as cores vêm da paleta ativa (ver theme.py)."""
import html

from PyQt6.QtCore import QEvent, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPalette
from PyQt6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from . import theme

_R = QPalette.ColorRole
_A = Qt.AlignmentFlag


def hline() -> QFrame:
    f = QFrame()
    f.setFrameShape(QFrame.Shape.HLine)
    f.setFrameShadow(QFrame.Shadow.Sunken)
    return f


def scaled_font(widget: QWidget, scale: float = 1.0, bold: bool = False) -> QFont:
    f = QFont(widget.font())
    if scale != 1.0 and f.pointSizeF() > 0:
        f.setPointSizeF(f.pointSizeF() * scale)
    f.setBold(bold)
    return f


class IconLabel(QLabel):
    """Ícone do tema atual em tamanho fixo."""

    def __init__(self, icon, size: int, parent=None):
        super().__init__(parent)
        self._icon = icon
        self._size = size
        self.setFixedSize(size + 4, size + 4)
        self.setAlignment(_A.AlignCenter)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self._refresh()

    def _refresh(self):
        self.setPixmap(theme.pixmap(self._icon, self._size, self.devicePixelRatioF()))

    def changeEvent(self, e):
        if e.type() == QEvent.Type.PaletteChange and hasattr(self, "_icon"):
            self._refresh()
        super().changeEvent(e)


class Heading(QLabel):
    """Título grande na cor de destaque do tema."""

    def __init__(self, text: str, scale: float = 1.4, parent=None):
        super().__init__(parent)
        self._text = text
        self.setTextFormat(Qt.TextFormat.RichText)
        self.setFont(scaled_font(self, scale))
        self.setWordWrap(True)
        self._render()

    def _render(self):
        color = theme.title_color(self.palette()).name()
        self.setText(f'<span style="color:{color}">{html.escape(self._text)}</span>')

    def changeEvent(self, e):
        if e.type() == QEvent.Type.PaletteChange and hasattr(self, "_text"):
            self._render()
        super().changeEvent(e)


class LinkLabel(QLabel):
    """Link de uma linha: sem sublinhado em repouso, sublinhado ao passar o mouse."""

    clicked = pyqtSignal()

    def __init__(self, text: str, kind: str = "link", scale: float = 1.0,
                 bold: bool = False, wrap: bool = True, parent=None):
        super().__init__(parent)
        self._text = text
        self._kind = kind  # "link" ou "title"
        self._hover = False
        self.setTextFormat(Qt.TextFormat.RichText)
        self.setWordWrap(wrap)
        self.setTextInteractionFlags(
            Qt.TextInteractionFlag.LinksAccessibleByMouse
            | Qt.TextInteractionFlag.LinksAccessibleByKeyboard
        )
        self.setFont(scaled_font(self, scale, bold))
        self.linkHovered.connect(self._on_hover)
        self.linkActivated.connect(lambda _l: self.clicked.emit())
        self._render()

    def _color(self) -> str:
        pal = self.palette()
        c = theme.title_color(pal) if self._kind == "title" else theme.link_color(pal)
        return c.name()

    def _render(self):
        deco = "underline" if self._hover else "none"
        self.setText(
            f'<a href="#" style="text-decoration:{deco}; color:{self._color()}">'
            f"{html.escape(self._text)}</a>"
        )

    def _on_hover(self, link: str):
        hover = bool(link)
        if hover != self._hover:
            self._hover = hover
            self._render()

    def changeEvent(self, e):
        if e.type() == QEvent.Type.PaletteChange and hasattr(self, "_text"):
            self._render()
        super().changeEvent(e)


class LinkList(QLabel):
    """Vários links na mesma linha, separados por barras, quebrando linha sozinhos."""

    activated = pyqtSignal(int)

    def __init__(self, labels, scale: float = 1.0, parent=None):
        super().__init__(parent)
        self._labels = list(labels)
        self._hover = -1
        self.setTextFormat(Qt.TextFormat.RichText)
        self.setWordWrap(True)
        self.setTextInteractionFlags(Qt.TextInteractionFlag.LinksAccessibleByMouse)
        self.setFont(scaled_font(self, scale))
        self.linkHovered.connect(self._on_hover)
        self.linkActivated.connect(lambda i: self.activated.emit(int(i)))
        self._render()

    def _render(self):
        pal = self.palette()
        link = theme.link_color(pal).name()
        sep = theme.muted_color(pal).name()
        parts = []
        for i, label in enumerate(self._labels):
            deco = "underline" if i == self._hover else "none"
            parts.append(
                f'<a href="{i}" style="text-decoration:{deco}; color:{link}">'
                f"{html.escape(label)}</a>"
            )
        glue = f' <span style="color:{sep}">&nbsp;|&nbsp;</span> '
        self.setText(glue.join(parts))

    def _on_hover(self, link: str):
        idx = int(link) if link else -1
        if idx != self._hover:
            self._hover = idx
            self._render()

    def changeEvent(self, e):
        if e.type() == QEvent.Type.PaletteChange and hasattr(self, "_labels"):
            self._render()
        super().changeEvent(e)


class Tile(QFrame):
    """Item clicável com ícone + texto, com realce ao passar o mouse (visões de ícones)."""

    clicked = pyqtSignal()

    def __init__(self, icon, text: str, icon_size: int = 32, tooltip: str = "",
                 rich: bool = False, parent=None):
        super().__init__(parent)
        self._hover = False
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(8, 6, 8, 6)
        lay.setSpacing(10)
        lay.addWidget(IconLabel(icon, icon_size), 0, _A.AlignVCenter)
        label = QLabel(text)
        if rich:
            label.setTextFormat(Qt.TextFormat.RichText)
        label.setWordWrap(True)
        label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        lay.addWidget(label, 1)
        if tooltip:
            self.setToolTip(tooltip)

    def enterEvent(self, e):
        self._hover = True
        self.update()
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._hover = False
        self.update()
        super().leaveEvent(e)

    def focusInEvent(self, e):
        self.update()
        super().focusInEvent(e)

    def focusOutEvent(self, e):
        self.update()
        super().focusOutEvent(e)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton and self.rect().contains(e.position().toPoint()):
            self.clicked.emit()
        super().mouseReleaseEvent(e)

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self.clicked.emit()
        else:
            super().keyPressEvent(e)

    def paintEvent(self, e):
        if self._hover or self.hasFocus():
            p = QPainter(self)
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            hl = self.palette().color(_R.Highlight)
            fill = QColor(hl)
            fill.setAlpha(55 if self.hasFocus() else 38)
            edge = QColor(hl)
            edge.setAlpha(150)
            p.setPen(edge)
            p.setBrush(fill)
            p.drawRoundedRect(self.rect().adjusted(0, 0, -1, -1), 3, 3)
        super().paintEvent(e)


class Sidebar(QFrame):
    """Painel lateral levemente tingido com a cor de destaque do tema."""

    def __init__(self, width: int = 236, parent=None):
        super().__init__(parent)
        self.setFixedWidth(width)

    def paintEvent(self, e):
        p = QPainter(self)
        pal = self.palette()
        p.fillRect(self.rect(), theme.tint(pal, 0.07))
        edge = theme.mix(pal.color(_R.Window), pal.color(_R.WindowText), 0.18)
        p.setPen(edge)
        p.drawLine(self.width() - 1, 0, self.width() - 1, self.height())


class Page(QWidget):
    """Fundo da página: cor de base + um degradê suave de destaque no topo."""

    def paintEvent(self, e):
        p = QPainter(self)
        pal = self.palette()
        p.fillRect(self.rect(), pal.color(_R.Base))
        h = min(170, self.height())
        c = theme.title_color(pal)
        c.setAlpha(36)
        g = QLinearGradient(0, 0, 0, h)
        g.setColorAt(0.0, c)
        c0 = QColor(c)
        c0.setAlpha(0)
        g.setColorAt(1.0, c0)
        p.fillRect(0, 0, self.width(), h, g)


class FlowGrid(QWidget):
    """Grade que troca o número de colunas conforme a largura disponível."""

    def __init__(self, items, min_col_width: int, max_cols: int = 2,
                 column_major: bool = False, hspacing: int = 28, vspacing: int = 14,
                 parent=None):
        super().__init__(parent)
        from PyQt6.QtWidgets import QGridLayout

        self._items = list(items)
        self._min = min_col_width
        self._max = max_cols
        self._major = column_major
        self._cols = 0
        self._grid = QGridLayout(self)
        self._grid.setContentsMargins(0, 0, 0, 0)
        self._grid.setHorizontalSpacing(hspacing)
        self._grid.setVerticalSpacing(vspacing)
        self._relayout(max_cols)

    def resizeEvent(self, e):
        cols = max(1, min(self._max, self.width() // self._min))
        if cols != self._cols:
            self._relayout(cols)
        super().resizeEvent(e)

    def _relayout(self, cols: int):
        for w in self._items:
            self._grid.removeWidget(w)
        n = len(self._items)
        rows = -(-n // cols) if cols else n
        for i, w in enumerate(self._items):
            if self._major:
                r, c = i % rows, i // rows
            else:
                r, c = i // cols, i % cols
            self._grid.addWidget(w, r, c, _A.AlignTop)
        for c in range(max(cols, self._cols) + 1):
            self._grid.setColumnStretch(c, 1 if c < cols else 0)
        self._cols = cols


class Breadcrumb(QFrame):
    """Barra de endereço: Painel de Controle › Categoria › ..."""

    def __init__(self, icon, parent=None):
        super().__init__(parent)
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setFrameShadow(QFrame.Shadow.Sunken)
        self.setBackgroundRole(_R.Base)
        self.setAutoFillBackground(True)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._lay = QHBoxLayout(self)
        self._lay.setContentsMargins(8, 3, 8, 3)
        self._lay.setSpacing(6)
        self._icon = icon

    def set_crumbs(self, crumbs):
        """crumbs: lista de (texto, callback|None). O último costuma ser None."""
        while self._lay.count():
            item = self._lay.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self._lay.addWidget(IconLabel(self._icon, 16))
        for i, (text, cb) in enumerate(crumbs):
            if i:
                sep = QLabel("›")
                sep.setEnabled(False)
                self._lay.addWidget(sep)
            if cb is None:
                self._lay.addWidget(QLabel(text))
            else:
                link = LinkLabel(text, wrap=False)
                link.clicked.connect(cb)
                self._lay.addWidget(link)
        self._lay.addStretch(1)
