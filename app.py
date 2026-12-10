"""Janela principal do Painel de Controle."""
import argparse
import html
import os
import re
import sys

from PyQt6.QtCore import QSettings, Qt, QTimer
from PyQt6.QtGui import QActionGroup, QIcon, QKeySequence, QShortcut
from PyQt6.QtWidgets import (
    QApplication,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QScrollArea,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from . import sysinfo, theme
from .backend import Backend
from .catalog import CATEGORIES, EXTRAS, Applet, Category, normalize
from .widgets import (
    Breadcrumb,
    FlowGrid,
    Heading,
    IconLabel,
    LinkLabel,
    LinkList,
    Page,
    Sidebar,
    Tile,
    hline,
)

APP_TITLE = "Painel de Controle"
VIEWS = {"category": "Categoria", "large": "Ícones grandes", "small": "Ícones pequenos"}
_A = Qt.AlignmentFlag


class MainWindow(QMainWindow):
    def __init__(self, backend: Backend, view: str = ""):
        super().__init__()
        self.backend = backend
        self.settings = QSettings("painel-controle", "painel-controle")
        self.view = view or str(self.settings.value("view", "category"))
        if self.view not in VIEWS:
            self.view = "category"
        self.cats = self._visible_catalog()
        self.by_id = {c.id: c for c in self.cats}
        self.history, self.pos = [], -1
        self.current = None

        self.setWindowTitle(APP_TITLE)
        self.setWindowIcon(theme.icon(("preferences-system",)))
        self.resize(1020, 660)

        root = QWidget()
        outer = QVBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        top = QWidget()
        bar = QHBoxLayout(top)
        bar.setContentsMargins(10, 8, 10, 8)
        bar.setSpacing(6)
        self.btn_back = self._nav_button(("go-previous", "arrow-left"), "‹", "Voltar (Alt+←)")
        self.btn_fwd = self._nav_button(("go-next", "arrow-right"), "›", "Avançar (Alt+→)")
        self.btn_back.clicked.connect(self.back)
        self.btn_fwd.clicked.connect(self.forward)
        self.crumbs = Breadcrumb(theme.icon(("preferences-system",)))
        self.search = QLineEdit()
        self.search.setPlaceholderText("Pesquisar Painel de Controle")
        self.search.setClearButtonEnabled(True)
        self.search.setMaximumWidth(280)
        self.search.setMinimumWidth(230)
        find = theme.icon(("edit-find", "system-search", "search"), fallback=())
        if not find.isNull():
            self.search.addAction(find, QLineEdit.ActionPosition.LeadingPosition)
        self._search_timer = QTimer(self)
        self._search_timer.setSingleShot(True)
        self._search_timer.setInterval(200)
        self._search_timer.timeout.connect(self._run_search)
        self.search.textChanged.connect(lambda _t: self._search_timer.start())
        bar.addWidget(self.btn_back)
        bar.addWidget(self.btn_fwd)
        bar.addWidget(self.crumbs, 1)
        bar.addSpacing(6)
        bar.addWidget(self.search)
        outer.addWidget(top)
        outer.addWidget(hline())

        self.body = QVBoxLayout()
        self.body.setContentsMargins(0, 0, 0, 0)
        outer.addLayout(self.body, 1)
        self.setCentralWidget(root)

        QShortcut(QKeySequence("Alt+Left"), self, activated=self.back)
        QShortcut(QKeySequence("Alt+Right"), self, activated=self.forward)
        QShortcut(QKeySequence("Alt+Home"), self, activated=lambda: self.navigate(("home",)))
        QShortcut(QKeySequence("Ctrl+F"), self, activated=self._focus_search)
        QShortcut(QKeySequence("F3"), self, activated=self._focus_search)

        self.navigate(("home",))

    # ---- catálogo visível ------------------------------------------------
    def _visible_catalog(self):
        out = []
        for cat in CATEGORIES:
            applets = []
            for ap in cat.applets:
                tasks = [t for t in ap.tasks if self.backend.available(t)]
                if tasks:
                    applets.append(Applet(ap.id, ap.label, ap.icons, tasks))
            if applets:
                out.append(Category(cat.id, cat.label, cat.icons, applets))
        return out

    def _home_tasks(self, cat):
        flat = [t for ap in cat.applets for t in ap.tasks]
        picked, seen = [], set()

        def add(t):
            key = self.backend.resolve(t)
            if key not in seen:
                seen.add(key)
                picked.append(t)

        for t in flat:
            if t.home and len(picked) < 3:
                add(t)
        for t in flat:
            if len(picked) >= 2:
                break
            add(t)
        return picked

    def _search(self, text):
        words = normalize(text).split()
        found, seen = [], set()
        for cat in self.cats:
            for ap in cat.applets:
                for t in ap.tasks:
                    label = normalize(t.label)
                    tokens = re.findall(r"\w+", normalize(" ".join((t.label, ap.label, cat.label, t.kw))))
                    if all(any(tok.startswith(w) for tok in tokens) for w in words):
                        key = self.backend.resolve(t)
                        if key in seen:
                            continue
                        seen.add(key)
                        score = sum(2 if w in label else 1 for w in words)
                        found.append((-score, len(found), cat, ap, t))
        found.sort(key=lambda r: (r[0], r[1]))
        return [(c, a, t) for _s, _i, c, a, t in found]

    # ---- navegação -------------------------------------------------------
    def _nav_button(self, names, fallback_text, tip):
        b = QToolButton()
        b.setAutoRaise(True)
        b.setToolTip(tip)
        b.setFixedSize(32, 32)
        ic = theme.icon(names, fallback=())
        if ic.isNull():
            b.setText(fallback_text)
        else:
            b.setIcon(ic)
        return b

    def navigate(self, loc, replace=False):
        if replace and self.pos >= 0:
            self.history[self.pos] = loc
        else:
            del self.history[self.pos + 1:]
            if not self.history or self.history[-1] != loc:
                self.history.append(loc)
            self.pos = len(self.history) - 1
        self._show(loc)

    def back(self):
        if self.pos > 0:
            self.pos -= 1
            self._show(self.history[self.pos])

    def forward(self):
        if self.pos < len(self.history) - 1:
            self.pos += 1
            self._show(self.history[self.pos])

    def set_view(self, key):
        self.view = key
        self.settings.setValue("view", key)
        if self.history and self.history[self.pos][0] == "home":
            self._show(("home",))

    def _show(self, loc):
        kind = loc[0]
        home = lambda: self.navigate(("home",))  # noqa: E731
        if kind == "home":
            page = self._build_home()
            if self.view == "category":
                crumbs = [(APP_TITLE, None)]
            else:
                crumbs = [(APP_TITLE, home), ("Todos os Itens do Painel de Controle", None)]
        elif kind == "cat" and loc[1] in self.by_id:
            cat = self.by_id[loc[1]]
            page = self._build_category(cat)
            crumbs = [(APP_TITLE, home), (cat.label, None)]
        elif kind == "system":
            page = self._build_system()
            sys_cat = self.by_id.get("sistema")
            crumbs = [(APP_TITLE, home)]
            if sys_cat:
                crumbs.append((sys_cat.label, lambda: self.navigate(("cat", "sistema"))))
            crumbs.append(("Sistema", None))
        elif kind == "search":
            page = self._build_search(loc[1])
            crumbs = [(APP_TITLE, home), ("Resultados da pesquisa", None)]
        else:
            page = self._build_home()
            crumbs = [(APP_TITLE, None)]

        if self.current is not None:
            self.body.removeWidget(self.current)
            self.current.deleteLater()
        self.current = page
        self.body.addWidget(page)
        self.crumbs.set_crumbs(crumbs)
        self.btn_back.setEnabled(self.pos > 0)
        self.btn_fwd.setEnabled(self.pos < len(self.history) - 1)
        if kind != "search" and self.search.text():
            self.search.blockSignals(True)
            self.search.clear()
            self.search.blockSignals(False)

    def _focus_search(self):
        self.search.setFocus()
        self.search.selectAll()

    def _run_search(self):
        text = self.search.text().strip()
        on_search = self.history and self.history[self.pos][0] == "search"
        if text:
            self.navigate(("search", text), replace=bool(on_search))
        elif on_search:
            self.back()

    def launch(self, task):
        argv = self.backend.resolve(task)
        if not argv:
            QMessageBox.information(self, APP_TITLE, "Este item não está disponível neste sistema.")
            return
        if argv[0] == "page":
            self.navigate((argv[1],))
        elif not self.backend.run(argv):
            QMessageBox.warning(self, APP_TITLE, f"Não foi possível abrir:\n{' '.join(argv)}")

    # ---- peças comuns ----------------------------------------------------
    @staticmethod
    def _frame(content, sidebar=None):
        frame = QWidget()
        h = QHBoxLayout(frame)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(0)
        if sidebar is not None:
            h.addWidget(sidebar)
        area = QScrollArea()
        area.setFrameShape(QFrame.Shape.NoFrame)
        area.setWidgetResizable(True)
        area.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        area.setWidget(content)
        h.addWidget(area, 1)
        return frame

    def _sidebar(self, links=(), also_categories=False):
        sb = Sidebar()
        v = QVBoxLayout(sb)
        v.setContentsMargins(18, 22, 14, 18)
        v.setSpacing(10)
        home = LinkLabel("Página Inicial do Painel de Controle")
        home.clicked.connect(lambda: self.navigate(("home",)))
        v.addWidget(home)
        for text, cb in links:
            link = LinkLabel(text)
            link.clicked.connect(cb)
            v.addWidget(link)
        if also_categories:
            v.addSpacing(6)
            v.addWidget(hline())
            for cat in self.cats:
                link = LinkLabel(cat.label)
                link.clicked.connect(lambda _=None, c=cat: self.navigate(("cat", c.id)))
                v.addWidget(link)
        v.addStretch(1)
        shown = {text for text, _cb in links}
        extras = [t for t in EXTRAS if t.label not in shown and self.backend.available(t)]
        if extras:
            v.addWidget(hline())
            head = QLabel("Consulte também")
            head.setEnabled(False)
            v.addWidget(head)
            for t in extras:
                link = LinkLabel(t.label)
                link.clicked.connect(lambda _=None, task=t: self.launch(task))
                v.addWidget(link)
        return sb

    def _view_selector(self):
        box = QWidget()
        h = QHBoxLayout(box)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(4)
        h.addWidget(QLabel("Exibir por:"))
        btn = QToolButton()
        btn.setText(VIEWS[self.view])
        btn.setAutoRaise(True)
        btn.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        menu = QMenu(btn)
        group = QActionGroup(menu)
        group.setExclusive(True)
        for key, label in VIEWS.items():
            act = menu.addAction(label)
            act.setCheckable(True)
            act.setChecked(key == self.view)
            group.addAction(act)
            act.triggered.connect(lambda _c=False, k=key: self.set_view(k))
        btn.setMenu(menu)
        h.addWidget(btn)
        return box

    # ---- páginas ---------------------------------------------------------
    def _build_home(self):
        page = Page()
        v = QVBoxLayout(page)
        v.setContentsMargins(40, 24, 40, 28)
        v.setSpacing(20)
        head = QHBoxLayout()
        head.addWidget(Heading("Ajuste as configurações do computador", 1.4), 1)
        head.addWidget(self._view_selector(), 0, _A.AlignTop)
        v.addLayout(head)

        if not self.cats:
            msg = QLabel(
                "Nenhum módulo de configurações do KDE foi encontrado neste sistema.\n"
                "Instale o KDE Plasma (plasma-desktop) e o kde-cli-tools, que fornece o kcmshell6."
            )
            msg.setWordWrap(True)
            v.addWidget(msg)
        elif self.view == "category":
            blocks = [self._category_block(c) for c in self.cats]
            v.addWidget(FlowGrid(blocks, 420, max_cols=2, column_major=True,
                                 hspacing=40, vspacing=22))
        else:
            small = self.view == "small"
            rows = sorted(((c, a) for c in self.cats for a in c.applets),
                          key=lambda ca: normalize(ca[1].label))
            tiles = []
            for cat, ap in rows:
                tip = "\n".join(t.label for t in ap.tasks)
                tile = Tile(theme.icon(ap.icons), ap.label, 20 if small else 40, tooltip=tip)
                tile.clicked.connect(lambda _=None, t=ap.tasks[0]: self.launch(t))
                tiles.append(tile)
            v.addWidget(FlowGrid(tiles, 200 if small else 270, max_cols=6,
                                 hspacing=6, vspacing=4))
        v.addStretch(1)
        return self._frame(page)

    def _category_block(self, cat):
        w = QWidget()
        h = QHBoxLayout(w)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(14)
        h.addWidget(IconLabel(theme.icon(cat.icons), 48), 0, _A.AlignTop)
        col = QVBoxLayout()
        col.setSpacing(3)
        title = LinkLabel(cat.label, kind="title", scale=1.2)
        title.clicked.connect(lambda _=None, c=cat: self.navigate(("cat", c.id)))
        col.addWidget(title)
        for t in self._home_tasks(cat):
            link = LinkLabel(t.label)
            link.clicked.connect(lambda _=None, task=t: self.launch(task))
            col.addWidget(link)
        col.addStretch(1)
        h.addLayout(col, 1)
        return w

    def _applet_block(self, ap):
        w = QWidget()
        h = QHBoxLayout(w)
        h.setContentsMargins(0, 12, 0, 12)
        h.setSpacing(16)
        h.addWidget(IconLabel(theme.icon(ap.icons), 40), 0, _A.AlignTop)
        col = QVBoxLayout()
        col.setSpacing(5)
        title = LinkLabel(ap.label, scale=1.15)
        title.clicked.connect(lambda _=None, t=ap.tasks[0]: self.launch(t))
        col.addWidget(title)
        tasks = LinkList([t.label for t in ap.tasks])
        tasks.activated.connect(lambda i, a=ap: self.launch(a.tasks[i]))
        col.addWidget(tasks)
        h.addLayout(col, 1)
        return w

    def _build_category(self, cat):
        page = Page()
        v = QVBoxLayout(page)
        v.setContentsMargins(34, 24, 34, 28)
        v.setSpacing(0)
        v.addWidget(Heading(cat.label, 1.4))
        v.addSpacing(8)
        for i, ap in enumerate(cat.applets):
            if i:
                v.addWidget(hline())
            v.addWidget(self._applet_block(ap))
        v.addStretch(1)
        return self._frame(page, self._sidebar(also_categories=True))

    def _build_search(self, text):
        results = self._search(text)
        page = Page()
        v = QVBoxLayout(page)
        v.setContentsMargins(40, 24, 40, 28)
        v.setSpacing(6)
        v.addWidget(Heading(f"Resultados da pesquisa para “{text}”", 1.3))
        v.addSpacing(10)
        if not results:
            v.addWidget(QLabel("Nenhum item corresponde à sua pesquisa."))
        muted = theme.muted_color(self.palette()).name()
        for cat, ap, t in results[:60]:
            label = (f"{html.escape(t.label)}<br>"
                     f'<span style="color:{muted}">{html.escape(cat.label)} › {html.escape(ap.label)}</span>')
            tile = Tile(theme.icon(ap.icons), label, 28, rich=True)
            tile.clicked.connect(lambda _=None, task=t: self.launch(task))
            v.addWidget(tile)
        v.addStretch(1)
        return self._frame(page, self._sidebar(also_categories=True))

    def _section_header(self, text):
        row = QHBoxLayout()
        row.setSpacing(10)
        row.addWidget(QLabel(text))
        line = hline()
        row.addWidget(line, 1)
        return row

    def _build_system(self):
        info = sysinfo.collect()
        page = Page()
        outer = QHBoxLayout(page)
        outer.setContentsMargins(36, 24, 36, 28)
        outer.setSpacing(30)
        left = QVBoxLayout()
        left.setSpacing(6)
        left.addWidget(Heading("Exibir informações básicas sobre o computador", 1.3))
        for title, rows in info["sections"]:
            left.addSpacing(14)
            left.addLayout(self._section_header(title))
            grid = QGridLayout()
            grid.setContentsMargins(18, 4, 0, 0)
            grid.setHorizontalSpacing(18)
            grid.setVerticalSpacing(6)
            for r, (k, val) in enumerate(rows):
                key = QLabel(f"{k}:")
                key.setMinimumWidth(190)
                value = QLabel(val)
                value.setWordWrap(True)
                value.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
                grid.addWidget(key, r, 0, _A.AlignTop)
                grid.addWidget(value, r, 1, _A.AlignTop)
            grid.setColumnStretch(1, 1)
            left.addLayout(grid)
        left.addStretch(1)
        outer.addLayout(left, 1)
        names = tuple(n for n in (info["logo"], f'distributor-logo-{info["id"]}' if info["id"] else "",
                                    f'start-here-{info["id"]}' if info["id"] else "",
                                    "distributor-logo", "start-here") if n)
        outer.addWidget(IconLabel(theme.icon(names, fallback=("computer",)), 128), 0, _A.AlignTop)

        links = []
        applet = next((a for a in self.by_id.get("sistema", Category("", "", ())).applets
                       if a.id == "sistema"), None)
        if applet:
            links = [(t.label, lambda _=None, task=t: self.launch(task))
                     for t in applet.tasks if not t.page]
        return self._frame(page, self._sidebar(links))


# ---- linha de comando ---------------------------------------------------
def _parse_loc(text: str):
    kind, _, arg = text.partition(":")
    if kind in ("cat", "search"):
        return (kind, arg)
    if kind in ("system", "home"):
        return (kind,)
    return ("home",)


def _debug_report(backend: Backend):
    print(f"kcmshell6:       {backend.kcmshell}")
    print(f"systemsettings:  {backend.systemsettings}")
    n = "desconhecido (não foi possível listar)" if backend.modules is None else len(backend.modules)
    print(f"módulos KDE detectados: {n}")
    missing = 0
    for cat in CATEGORIES:
        for ap in cat.applets:
            for t in ap.tasks:
                if not backend.available(t):
                    missing += 1
                    cand = ", ".join(t.kcm or tuple(c[0] for c in t.cmd))
                    print(f"  indisponível: {cat.label} > {ap.label} > {t.label}  [{cand}]")
    print(f"itens escondidos por falta de módulo/programa: {missing}")


def _ensure_icon_paths():
    """Garante que as pastas de ícones do sistema estejam na busca (fora do KDE o Qt pode não listá-las)."""
    paths = list(QIcon.themeSearchPaths())
    dirs = os.environ.get("XDG_DATA_DIRS", "/usr/local/share:/usr/share").split(":")
    for base in [os.path.expanduser("~/.local/share")] + dirs:
        d = os.path.join(base, "icons")
        if os.path.isdir(d) and d not in paths:
            paths.append(d)
    legacy = os.path.expanduser("~/.icons")
    if os.path.isdir(legacy) and legacy not in paths:
        paths.append(legacy)
    QIcon.setThemeSearchPaths(paths)
    if not QIcon.fallbackThemeName():
        QIcon.setFallbackThemeName("hicolor")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="painel-de-controle",
                                 description="Painel de Controle para o KDE Plasma")
    ap.add_argument("--debug-kcm", action="store_true",
                    help="mostra quais módulos do KDE foram achados e quais itens ficaram escondidos")
    ap.add_argument("--view", choices=list(VIEWS), default="", help="visão inicial")
    ap.add_argument("--assume-available", action="store_true",
                    help="não escondas itens sem módulo (só para pré-visualizar fora do KDE)")
    ap.add_argument("--go", default="home", help="home | cat:<id> | system | search:<texto>")
    ap.add_argument("--shot", metavar="ARQUIVO.png", help="salva uma captura da janela e sai")
    ap.add_argument("--size", default="1020x660")
    args, qt_args = ap.parse_known_args(argv if argv is not None else sys.argv[1:])

    app = QApplication([sys.argv[0]] + qt_args)
    app.setApplicationName("painel-controle")
    app.setApplicationDisplayName(APP_TITLE)
    app.setDesktopFileName("painel-controle")
    _ensure_icon_paths()
    forced = os.environ.get("PAINEL_ICON_THEME")
    if forced:
        QIcon.setThemeName(forced)
    elif not QIcon.themeName():
        QIcon.setThemeName("breeze")  # só vale fora do KDE; no Plasma o tema vem do sistema

    backend = Backend(assume_available=args.assume_available)
    if args.debug_kcm:
        _debug_report(backend)
    win = MainWindow(backend, args.view)
    try:
        w, h = (int(x) for x in args.size.lower().split("x"))
        win.resize(w, h)
    except ValueError:
        pass
    loc = _parse_loc(args.go)
    if loc != ("home",):
        win.navigate(loc)
    win.show()
    if args.shot:
        def snap():
            win.grab().save(args.shot)
            app.quit()
        QTimer.singleShot(500, snap)
    return app.exec()
