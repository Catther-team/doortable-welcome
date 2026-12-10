"""Janela do Boas-vindas."""
import argparse
import os
import sys

from PyQt6.QtCore import QSize, Qt, QTimer
from PyQt6.QtGui import QIcon, QKeySequence, QShortcut
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from painel_controle import theme
from painel_controle.widgets import Sidebar, hline

from . import config, drivers, kde
from .pages import STEPS, AppsPage, DriversPage, FirstStepsPage, SystemPage, WelcomePage

TITLE = "Boas-vindas"
PAGE_NAMES = {"boas-vindas": 0, "primeiros-passos": 1, "apps": 2, "sistema": 3, "drivers": 4}


class MainWindow(QMainWindow):
    def __init__(self, start: int = 0):
        super().__init__()
        self.setWindowTitle(TITLE)
        self.setWindowIcon(theme.icon(("help-about", "start-here")))
        self.resize(780, 580)
        self.setMinimumSize(660, 480)

        root = QWidget()
        outer = QVBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)

        side = Sidebar(200)
        sl = QVBoxLayout(side)
        sl.setContentsMargins(0, 8, 1, 8)
        self.list = QListWidget()
        self.list.setFrameShape(QFrame.Shape.NoFrame)
        self.list.setIconSize(QSize(22, 22))
        self.list.setSpacing(1)
        self.list.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.list.viewport().setAutoFillBackground(False)
        for title, _desc, icons in STEPS:
            item = QListWidgetItem(theme.icon(icons), title)
            item.setSizeHint(QSize(0, 40))
            self.list.addItem(item)
        sl.addWidget(self.list)
        body.addWidget(side)

        self.stack = QStackedWidget()
        self.pages = [WelcomePage(self), FirstStepsPage(self), AppsPage(self),
                      SystemPage(self), DriversPage(self)]
        for page in self.pages:
            area = QScrollArea()
            area.setFrameShape(QFrame.Shape.NoFrame)
            area.setWidgetResizable(True)
            area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
            area.setWidget(page)
            self.stack.addWidget(area)
        body.addWidget(self.stack, 1)
        outer.addLayout(body, 1)

        outer.addWidget(hline())
        foot = QHBoxLayout()
        foot.setContentsMargins(14, 8, 14, 8)
        foot.addStretch(1)
        self.check = QCheckBox("Mostrar esta janela ao iniciar")
        self.check.setChecked(config.show_at_start())
        self.check.toggled.connect(config.set_show_at_start)
        foot.addWidget(self.check)
        outer.addLayout(foot)
        self.setCentralWidget(root)

        self.list.currentRowChanged.connect(self._on_row)
        for i in range(len(STEPS)):
            QShortcut(QKeySequence(f"Ctrl+{i + 1}"), self, activated=lambda n=i: self.go(n))
        self.go(start)

    def go(self, index: int):
        self.list.setCurrentRow(max(0, min(index, len(STEPS) - 1)))

    def _on_row(self, row: int):
        if row < 0:
            return
        self.stack.setCurrentIndex(row)
        self.pages[row].on_show()


def _ensure_icon_paths():
    paths = list(QIcon.themeSearchPaths())
    dirs = os.environ.get("XDG_DATA_DIRS", "/usr/local/share:/usr/share").split(":")
    for base in [os.path.expanduser("~/.local/share")] + dirs:
        d = os.path.join(base, "icons")
        if os.path.isdir(d) and d not in paths:
            paths.append(d)
    QIcon.setThemeSearchPaths(paths)
    if not QIcon.fallbackThemeName():
        QIcon.setFallbackThemeName("hicolor")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="boas-vindas", description="Boas-vindas para o KDE Plasma")
    ap.add_argument("--autostart", action="store_true",
                    help="modo de início de sessão: só abre se 'Mostrar ao iniciar' estiver marcado")
    ap.add_argument("--page", default="boas-vindas", help="boas-vindas | primeiros-passos | apps | sistema | drivers")
    ap.add_argument("--demo", action="store_true",
                    help="dados de exemplo (drivers, tema) para ver as telas fora do KDE; não muda nada")
    ap.add_argument("--shot", metavar="ARQUIVO.png", help="salva uma captura e sai")
    ap.add_argument("--size", default="780x580")
    args, qt_args = ap.parse_known_args(argv if argv is not None else sys.argv[1:])

    if args.autostart and not config.show_at_start():
        return 0
    if args.demo:
        kde.DEMO = True
        drivers.DEMO = True

    app = QApplication([sys.argv[0]] + qt_args)
    app.setApplicationName("boas-vindas")
    app.setApplicationDisplayName(TITLE)
    app.setDesktopFileName("boas-vindas")
    _ensure_icon_paths()
    forced = os.environ.get("PAINEL_ICON_THEME")
    if forced:
        QIcon.setThemeName(forced)
    elif not QIcon.themeName():
        QIcon.setThemeName("breeze")

    start = PAGE_NAMES.get(args.page, 0)
    win = MainWindow(start)
    try:
        w, h = (int(x) for x in args.size.lower().split("x"))
        win.resize(w, h)
    except ValueError:
        pass
    win.show()
    if args.shot:
        def snap():
            win.grab().save(args.shot)
            app.quit()
        QTimer.singleShot(900, snap)
    return app.exec()
