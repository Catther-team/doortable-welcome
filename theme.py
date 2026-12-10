"""Cores e ícones derivados do tema ativo (Qt/KDE).

Nada aqui é fixo: tudo vem da paleta e do tema de ícones do sistema, então o
painel acompanha o tema claro/escuro e o conjunto de ícones que o KDE estiver usando.
"""
from PyQt6.QtCore import QSize
from PyQt6.QtGui import QColor, QIcon, QPalette

_R = QPalette.ColorRole


def luma(c: QColor) -> float:
    return 0.299 * c.redF() + 0.587 * c.greenF() + 0.114 * c.blueF()


def mix(a: QColor, b: QColor, t: float) -> QColor:
    """Mistura a→b; t=0 devolve a, t=1 devolve b."""
    return QColor.fromRgbF(
        a.redF() * (1 - t) + b.redF() * t,
        a.greenF() * (1 - t) + b.greenF() * t,
        a.blueF() * (1 - t) + b.blueF() * t,
    )


def title_color(pal: QPalette) -> QColor:
    """Cor dos títulos: o destaque do tema, assentado em direção ao texto para dar contraste."""
    base = pal.color(_R.Base)
    text = pal.color(_R.WindowText)
    c = mix(pal.color(_R.Highlight), text, 0.35)
    if abs(luma(c) - luma(base)) < 0.35:
        c = mix(c, text, 0.6)
    return c


def link_color(pal: QPalette) -> QColor:
    return pal.color(_R.Link)


def muted_color(pal: QPalette) -> QColor:
    return mix(pal.color(_R.WindowText), pal.color(_R.Base), 0.45)


def tint(pal: QPalette, amount: float = 0.07) -> QColor:
    """Fundo levemente tingido com a cor de destaque (usado na barra lateral)."""
    return mix(pal.color(_R.Window), pal.color(_R.Highlight), amount)


def icon(names, fallback=("preferences-system",)) -> QIcon:
    """Primeiro ícone existente no tema atual, na ordem dada."""
    for name in tuple(names) + tuple(fallback):
        ic = QIcon.fromTheme(name)
        if not ic.isNull():
            return ic
    return QIcon()


def pixmap(ic: QIcon, size: int, dpr: float = 1.0):
    try:
        return ic.pixmap(QSize(size, size), dpr)
    except TypeError:  # versões antigas do binding
        return ic.pixmap(size, size)
