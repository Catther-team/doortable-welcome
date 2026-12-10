"""Páginas do Boas-vindas. Cores e ícones vêm do tema ativo (via painel_controle.theme)."""
import html
from pathlib import Path

from PyQt6.QtCore import QEvent, QProcess, QRectF, QSize, Qt, QThread, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QPainter, QPainterPath, QPalette, QPixmap
from PyQt6.QtWidgets import (
    QAbstractButton,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from painel_controle import sysinfo, theme
from painel_controle.widgets import Heading, IconLabel, LinkLabel, Page, Tile, hline, scaled_font

from . import avatar, config, drivers, kde, util

_A = Qt.AlignmentFlag
_R = QPalette.ColorRole

STEPS = (
    ("Boas-vindas", "Conheça o seu sistema.",
     ("go-home", "user-home", "start-here")),
    ("Primeiros passos", "Escolha sua foto de perfil e o tema da área de trabalho.",
     ("help-hint", "dialog-information", "emblem-favorite")),
    ("Baixar apps", "Conheça o Discover, a loja de programas do sistema.",
     ("system-software-install", "plasmadiscover", "applications-all")),
    ("Configure seu sistema", "Veja como usar o Painel de Controle.",
     ("preferences-system", "configure")),
    ("Instalar drivers", "Procure drivers para a placa de vídeo e de rede.",
     ("cpu", "hwinfo", "preferences-desktop-peripherals")),
)


def esc(text: str) -> str:
    return html.escape(text)


def bold_label(text: str, scale: float = 1.2) -> QLabel:
    lab = QLabel(text)
    lab.setFont(scaled_font(lab, scale, bold=True))
    return lab


class MutedLabel(QLabel):
    """Texto secundário: cor atenuada tirada do tema (legível em claro e escuro)."""

    def __init__(self, text: str = "", parent=None):
        super().__init__(parent)
        self._t = text
        self.setTextFormat(Qt.TextFormat.RichText)
        self.setWordWrap(True)
        self._render()

    def setText(self, text: str):  # noqa: N802 (nome do Qt)
        self._t = text
        self._render()

    def _render(self):
        color = theme.muted_color(self.palette()).name()
        QLabel.setText(self, f'<span style="color:{color}">{esc(self._t)}</span>')

    def changeEvent(self, e):
        if e.type() == QEvent.Type.PaletteChange and hasattr(self, "_t"):
            self._render()
        super().changeEvent(e)


def text_label(text: str, muted: bool = False) -> QLabel:
    if muted:
        return MutedLabel(text)
    lab = QLabel(text)
    lab.setWordWrap(True)
    return lab


# ---- widgets próprios ---------------------------------------------------
class AvatarLabel(QLabel):
    """Foto do perfil em círculo (ou um ícone genérico quando não há foto)."""

    def __init__(self, size: int = 96, parent=None):
        super().__init__(parent)
        self._size = size
        self._pix = None
        self.setFixedSize(size, size)

    def set_path(self, path):
        self._pix = QPixmap(str(path)) if path else None
        if self._pix is not None and self._pix.isNull():
            self._pix = None
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        r = QRectF(1, 1, self._size - 2, self._size - 2)
        clip = QPainterPath()
        clip.addEllipse(r)
        pal = self.palette()
        p.fillPath(clip, theme.tint(pal, 0.18))
        p.save()
        p.setClipPath(clip)
        if self._pix:
            side = min(self._pix.width(), self._pix.height())
            src = QRectF((self._pix.width() - side) / 2, (self._pix.height() - side) / 2, side, side)
            p.drawPixmap(r, self._pix, src)
        else:
            ic = theme.icon(("user-identity", "system-users", "user-properties"))
            inner = int(self._size * 0.6)
            off = (self._size - inner) // 2
            p.drawPixmap(off, off, theme.pixmap(ic, inner, self.devicePixelRatioF()))
        p.restore()
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(theme.mix(pal.color(_R.Window), pal.color(_R.WindowText), 0.3))
        p.drawEllipse(r)


_PREVIEW = {
    "light": ("#eff0f1", "#dcdfe1", "#bdc3c7"),
    "dark": ("#31363b", "#232629", "#5c6166"),
    "twilight": ("#eff0f1", "#232629", "#bdc3c7"),
}


class ThemeCard(QFrame):
    """Miniatura clicável de um tema (claro/escuro/crepúsculo)."""

    clicked = pyqtSignal()

    def __init__(self, label: str, mode: str, parent=None):
        super().__init__(parent)
        self._label, self._mode = label, mode
        self.selected = False
        self._hover = False
        self.setFixedSize(150, 122)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    def set_selected(self, value: bool):
        self.selected = value
        self.update()

    def enterEvent(self, e):
        self._hover = True
        self.update()

    def leaveEvent(self, e):
        self._hover = False
        self.update()

    def mouseReleaseEvent(self, e):
        if self.isEnabled() and e.button() == Qt.MouseButton.LeftButton \
                and self.rect().contains(e.position().toPoint()):
            self.clicked.emit()

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self.clicked.emit()
        else:
            super().keyPressEvent(e)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        pal = self.palette()
        hl = pal.color(_R.Highlight)
        if not self.isEnabled():
            p.setOpacity(0.45)
        if self.selected or self._hover:
            edge = QColor(hl)
            edge.setAlpha(255 if self.selected else 140)
            fill = QColor(hl)
            fill.setAlpha(40 if self.selected else 22)
            p.setPen(edge)
            p.setBrush(fill)
            p.drawRoundedRect(QRectF(1, 1, self.width() - 2, self.height() - 2), 7, 7)
        bg, bar, line = (QColor(c) for c in _PREVIEW[self._mode])
        win = QRectF(14, 10, self.width() - 28, 74)
        path = QPainterPath()
        path.addRoundedRect(win, 5, 5)
        p.fillPath(path, bg)
        p.save()
        p.setClipPath(path)
        p.fillRect(QRectF(win.x(), win.y(), win.width(), 15), bar)
        p.restore()
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(line))
        p.drawRoundedRect(QRectF(24, 38, 66, 6), 3, 3)
        p.drawRoundedRect(QRectF(24, 50, 90, 6), 3, 3)
        p.setBrush(hl)
        p.drawRoundedRect(QRectF(24, 64, 44, 8), 4, 4)
        for i in range(3):
            p.setBrush(QColor(line))
            p.drawEllipse(QRectF(win.right() - 14 - i * 11, win.y() + 4, 7, 7))
        p.setPen(pal.color(_R.WindowText))
        f = QFont(self.font())
        f.setBold(self.selected)
        p.setFont(f)
        p.drawText(QRectF(0, 90, self.width(), 26), int(_A.AlignCenter), self._label)


class Swatch(QAbstractButton):
    """Bolinha de cor de destaque."""

    def __init__(self, name: str, color: str, parent=None):
        super().__init__(parent)
        self._color = QColor(color)
        self.selected = False
        self.setToolTip(name)
        self.setFixedSize(30, 30)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def set_selected(self, value: bool):
        self.selected = value
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if not self.isEnabled():
            p.setOpacity(0.45)
        pal = self.palette()
        if self.selected:
            p.setPen(QColor(pal.color(_R.WindowText)))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(QRectF(1.5, 1.5, 27, 27))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(self._color)
        p.drawEllipse(QRectF(5, 5, 20, 20))


# ---- base ---------------------------------------------------------------
class PageBase(Page):
    def __init__(self, win):
        super().__init__()
        self.win = win
        self.v = QVBoxLayout(self)
        self.v.setContentsMargins(32, 26, 32, 26)
        self.v.setSpacing(22)
        self._shown = False

    def on_show(self):
        """Chamado quando a página aparece (a primeira vez e as seguintes)."""

    def run_async(self, argv, done):
        """Roda um comando sem travar a janela; done(ok, saída)."""
        proc = QProcess(self)
        proc.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        state = {"called": False}

        def finish(ok, out):
            if not state["called"]:
                state["called"] = True
                done(ok, out)

        proc.finished.connect(lambda code, _s: finish(code == 0, bytes(proc.readAll()).decode(errors="replace")))
        proc.errorOccurred.connect(lambda _e: finish(False, "Não foi possível executar o comando."))
        proc.start(argv[0], list(argv[1:]))

    def section(self, icons, title: str, text: str, icon_size: int = 64):
        """Bloco no estilo do Mint: ícone grande, título em negrito, texto e (depois) botões."""
        row = QHBoxLayout()
        row.setSpacing(20)
        row.addWidget(IconLabel(theme.icon(icons), icon_size), 0, _A.AlignTop)
        col = QVBoxLayout()
        col.setSpacing(7)
        col.addWidget(bold_label(title))
        col.addWidget(text_label(text))
        row.addLayout(col, 1)
        return row, col


# ---- 1. Boas-vindas -----------------------------------------------------
class WelcomePage(PageBase):
    def __init__(self, win):
        super().__init__(win)
        brand = config.branding()
        osr = sysinfo.os_release()
        system = brand.get("nome") or osr.get("NAME") or "seu novo sistema"
        self.v.addWidget(Heading(f"Bem-vindo(a), {config.user_display_name()}!", 1.6))
        intro = brand.get("texto") or (
            f"Este é o {system}. Em poucos passos você deixa tudo do seu jeito: escolhe o tema, "
            "instala os programas que quer e confere os drivers. Você pode voltar aqui quando "
            "quiser, pelo menu de aplicativos.")
        self.v.addWidget(text_label(intro))

        card = QFrame()
        card.setFrameShape(QFrame.Shape.StyledPanel)
        card.setBackgroundRole(_R.Base)
        card.setAutoFillBackground(True)
        row = QHBoxLayout(card)
        row.setContentsMargins(18, 14, 18, 14)
        row.setSpacing(18)
        names = tuple(n for n in (brand.get("logo", ""), osr.get("LOGO", ""),
                                  f"distributor-logo-{osr.get('ID', '')}" if osr.get("ID") else "",
                                  "distributor-logo", "start-here") if n)
        row.addWidget(IconLabel(theme.icon(names, fallback=("computer",)), 64), 0, _A.AlignVCenter)
        col = QVBoxLayout()
        col.setSpacing(3)
        col.addWidget(bold_label(osr.get("PRETTY_NAME") or system, 1.15))
        col.addWidget(text_label(f"Ambiente: {sysinfo.desktop_name()}  ·  Kernel: {sysinfo.platform.release()}"))
        row.addLayout(col, 1)
        self.v.addWidget(card)

        g = QVBoxLayout()
        g.setSpacing(3)
        g.addWidget(bold_label("Comece por aqui", 1.1))
        g.addSpacing(4)
        for idx in range(1, len(STEPS)):
            title, desc, icons = STEPS[idx]
            tile = Tile(theme.icon(icons), f"<b>{esc(title)}</b><br>{esc(desc)}", 32, rich=True)
            tile.clicked.connect(lambda _=None, i=idx: self.win.go(i))
            g.addWidget(tile)
        self.v.addLayout(g)
        if brand.get("site"):
            link = LinkLabel(brand.get("site_texto") or brand["site"])
            link.clicked.connect(lambda: util.launch(["xdg-open", brand["site"]]))
            self.v.addWidget(link)
        self.v.addStretch(1)


# ---- 2. Primeiros passos ------------------------------------------------
class FirstStepsPage(PageBase):
    def __init__(self, win):
        super().__init__(win)
        self.v.addWidget(Heading("Primeiros passos", 1.6))
        self._build_photo()
        self.v.addWidget(hline())
        self._build_theme()
        self.v.addStretch(1)

    # foto
    def _build_photo(self):
        row = QHBoxLayout()
        row.setSpacing(20)
        self.avatar = AvatarLabel(96)
        self.avatar.set_path(avatar.current_path())
        row.addWidget(self.avatar, 0, _A.AlignTop)
        col = QVBoxLayout()
        col.setSpacing(7)
        col.addWidget(bold_label("Foto do perfil"))
        col.addWidget(text_label("Escolha uma foto para você. Ela aparece na tela de login e no menu. "
                                 "A imagem é recortada em quadrado automaticamente."))
        btns = QHBoxLayout()
        self.btn_photo = QPushButton("Escolher foto…")
        self.btn_photo.clicked.connect(self._choose_photo)
        self.btn_remove = QPushButton("Remover foto")
        self.btn_remove.clicked.connect(self._remove_photo)
        btns.addWidget(self.btn_photo)
        btns.addWidget(self.btn_remove)
        btns.addStretch(1)
        col.addLayout(btns)
        self.photo_msg = text_label("", muted=True)
        col.addWidget(self.photo_msg)
        row.addLayout(col, 1)
        self.v.addLayout(row)
        self._sync_photo_buttons()

    def _sync_photo_buttons(self):
        self.btn_remove.setEnabled(avatar.current_path() is not None)

    def _choose_photo(self):
        start = Path.home() / "Imagens"
        path, _f = QFileDialog.getOpenFileName(
            self, "Escolher foto do perfil", str(start if start.is_dir() else Path.home()),
            "Imagens (*.png *.jpg *.jpeg *.webp *.bmp *.gif)")
        if not path:
            return
        ok, msg = avatar.set_avatar(path)
        self.photo_msg.setText(msg)
        if ok:
            self.avatar.set_path(avatar.current_path())
        self._sync_photo_buttons()

    def _remove_photo(self):
        ok, msg = avatar.remove_avatar()
        self.photo_msg.setText(msg)
        self.avatar.set_path(avatar.current_path())
        self._sync_photo_buttons()

    # tema
    def _build_theme(self):
        g = QVBoxLayout()
        g.setSpacing(9)
        self.v.addLayout(g)
        g.addWidget(bold_label("Tema da área de trabalho"))
        g.addWidget(text_label("Primeiro, deixe o sistema com a sua cara: escolha o tema e a cor de destaque. "
                               "A mudança é aplicada na hora."))
        avail = kde.available_themes()
        self.cards = {}
        cards = QHBoxLayout()
        cards.setSpacing(14)
        current = kde.current_theme()
        for _key, label, tid, mode in kde.THEMES:
            if avail is not None and tid not in avail:
                continue
            card = ThemeCard(label, mode)
            card.setEnabled(avail is not None)
            card.set_selected(tid == current)
            card.clicked.connect(lambda _=None, t=tid, lb=label: self._apply_theme(t, lb))
            self.cards[tid] = card
            cards.addWidget(card)
        cards.addStretch(1)
        g.addLayout(cards)

        g.addSpacing(6)
        g.addWidget(bold_label("Cor de destaque", 1.05))
        swatches = QHBoxLayout()
        swatches.setSpacing(6)
        self.swatches = {}
        accent = kde.current_accent().lower()
        for name, color in kde.ACCENTS:
            sw = Swatch(name, color)
            sw.setEnabled(avail is not None)
            sw.set_selected(color == accent)
            sw.clicked.connect(lambda _=False, c=color, n=name: self._apply_accent(c, n))
            self.swatches[color] = sw
            swatches.addWidget(sw)
        swatches.addStretch(1)
        g.addLayout(swatches)

        self.theme_msg = text_label(
            "" if avail is not None else
            "Esta parte precisa do KDE Plasma 6 (o comando plasma-apply-lookandfeel não foi encontrado).",
            muted=True)
        g.addWidget(self.theme_msg)
        more = LinkLabel("Mais opções de aparência no Painel de Controle")
        more.clicked.connect(lambda: util.launch(util.painel_argv("--go", "cat:aparencia")))
        g.addWidget(more)

    def _apply_theme(self, tid, label):
        for t, card in self.cards.items():
            card.set_selected(t == tid)
        self.theme_msg.setText(f"Aplicando o tema {label}…")
        self.run_async(kde.theme_argv(tid), lambda ok, out: self.theme_msg.setText(
            f"Tema {label} aplicado." if ok else "Não consegui aplicar o tema. " + out[:160]))

    def _apply_accent(self, color, name):
        for c, sw in self.swatches.items():
            sw.set_selected(c == color)
        self.theme_msg.setText(f"Aplicando a cor {name.lower()}…")
        self.run_async(kde.accent_argv(color), lambda ok, out: self.theme_msg.setText(
            f"Cor de destaque {name.lower()} aplicada." if ok else
            "Esta versão do Plasma não aceitou a mudança de cor por aqui. Use Aparência > Cores."))


# ---- 3. Baixar apps -----------------------------------------------------
SUGGESTIONS = (
    ("Firefox", "Navegador da web", "org.mozilla.firefox", ("firefox", "firefox-esr", "internet-web-browser")),
    ("VLC", "Vídeos e músicas", "org.videolan.VLC", ("vlc", "multimedia-player")),
    ("LibreOffice", "Documentos, planilhas e slides", "org.libreoffice.LibreOffice",
     ("libreoffice-startcenter", "libreoffice-main", "applications-office")),
    ("GIMP", "Edição de imagens", "org.gimp.GIMP", ("gimp", "applications-graphics")),
    ("Kdenlive", "Edição de vídeo", "org.kde.kdenlive", ("kdenlive", "applications-multimedia")),
    ("OBS Studio", "Gravar e transmitir a tela", "com.obsproject.Studio", ("obs", "com.obsproject.Studio")),
    ("Discord", "Conversas por voz e texto", "com.discordapp.Discord", ("discord", "internet-chat")),
    ("Steam", "Jogos", "com.valvesoftware.Steam", ("steam", "applications-games")),
)
FLATHUB_URL = "https://dl.flathub.org/repo/flathub.flatpakrepo"


class AppsPage(PageBase):
    def __init__(self, win):
        super().__init__(win)
        self.v.addWidget(Heading("Baixar apps", 1.6))
        row, col = self.section(
            ("plasmadiscover", "system-software-install", "applications-all"),
            "Discover: a loja de programas",
            "O Discover é onde você encontra, instala, atualiza e remove programas, sem abrir terminal. "
            "Procure pelo nome ou navegue pelas categorias.")
        self.discover = util.have("plasma-discover")
        btns = QHBoxLayout()
        b = QPushButton("Abrir o Discover")
        b.setDefault(True)
        b.setEnabled(self.discover or kde.DEMO)
        b.clicked.connect(lambda: util.launch(["plasma-discover"]))
        btns.addWidget(b)
        btns.addStretch(1)
        col.addLayout(btns)
        if not self.discover and not kde.DEMO:
            col.addWidget(text_label("O Discover não está instalado. Instale com: sudo apt install plasma-discover",
                                     muted=True))
        else:
            quick = QHBoxLayout()
            quick.setSpacing(18)
            for label, mode in (("Programas instalados", "installed"), ("Atualizações", "update")):
                link = LinkLabel(label, wrap=False)
                link.clicked.connect(lambda _=None, m=mode: util.launch(["plasma-discover", "--mode", m]))
                quick.addWidget(link)
            quick.addStretch(1)
            col.addLayout(quick)
        self.v.addLayout(row)
        self.v.addWidget(hline())

        grid = QVBoxLayout()
        grid.setSpacing(2)
        grid.addWidget(bold_label("Sugestões para começar", 1.1))
        grid.addSpacing(4)
        for name, desc, appid, icons in SUGGESTIONS:
            tile = Tile(theme.icon(icons, fallback=("applications-other",)),
                        f"<b>{esc(name)}</b><br>{esc(desc)}", 32, rich=True)
            tile.clicked.connect(lambda _=None, a=appid: self._open_app(a))
            grid.addWidget(tile)
        self.v.addLayout(grid)
        self.v.addWidget(text_label("Se um programa não aparecer, ele pode não estar nas fontes ativas do sistema. "
                                    "Veja o Flathub abaixo.", muted=True))

        self.flatpak = QVBoxLayout()
        self.v.addWidget(hline())
        self.v.addLayout(self.flatpak)
        self._build_flatpak()
        self.v.addStretch(1)

    def _open_app(self, appid):
        if self.discover or kde.DEMO:
            util.launch(["plasma-discover", f"appstream://{appid}"])
        else:
            QMessageBox.information(self, "Boas-vindas", "O Discover não está instalado.")

    def _flathub_enabled(self):
        if kde.DEMO:
            return False
        ok, out = util.run(["flatpak", "remotes", "--columns=name"])
        return ok and "flathub" in out.lower()

    def _build_flatpak(self):
        while self.flatpak.count():
            item = self.flatpak.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.flatpak.addWidget(bold_label("Flathub (Flatpak)", 1.1))
        if not (util.have("flatpak") or kde.DEMO):
            self.flatpak.addWidget(text_label(
                "O Flatpak não está instalado. Sem ele, o Discover mostra só os programas do repositório do sistema.",
                muted=True))
            return
        if self._flathub_enabled():
            self.flatpak.addWidget(text_label("O Flathub está ativado: milhares de programas extras no Discover."))
            return
        self.flatpak.addWidget(text_label(
            "O Flathub é uma grande loja de programas atualizados. Ative para o seu usuário e eles passam a "
            "aparecer no Discover (precisa do pacote plasma-discover-backend-flatpak)."))
        btn = QPushButton("Ativar o Flathub")
        self.flatpak_msg = text_label("", muted=True)

        def done(ok, out):
            if ok:
                self._build_flatpak()
            else:
                self.flatpak_msg.setText("Não consegui ativar o Flathub: " + out[:160])
                btn.setEnabled(True)

        def clicked():
            btn.setEnabled(False)
            self.flatpak_msg.setText("Ativando…")
            argv = ["true"] if kde.DEMO else ["flatpak", "remote-add", "--user", "--if-not-exists",
                                              "flathub", FLATHUB_URL]
            self.run_async(argv, done)

        btn.clicked.connect(clicked)
        row = QHBoxLayout()
        row.addWidget(btn)
        row.addStretch(1)
        wrap = QWidget()
        wl = QVBoxLayout(wrap)
        wl.setContentsMargins(0, 0, 0, 0)
        wl.addLayout(row)
        wl.addWidget(self.flatpak_msg)
        self.flatpak.addWidget(wrap)


# ---- 4. Configure seu sistema ------------------------------------------
TIPS = (
    ("view-list-icons", "Categorias",
     "Na tela inicial, cada categoria reúne configurações parecidas. Clique no título para ver tudo dela."),
    ("emblem-links", "Tarefas",
     "Os links logo abaixo do título são atalhos para o que você mais faz, como trocar o tema."),
    ("edit-find", "Busca",
     "Digite no campo de pesquisa (ou aperte Ctrl+F). Não precisa de acentos: “resolucao” acha “resolução”."),
    ("view-grid", "Todos os itens",
     "Em “Exibir por”, escolha ícones grandes ou pequenos para ver tudo em ordem alfabética."),
    ("go-previous", "Voltar e avançar",
     "A barra de endereço mostra onde você está e deixa voltar para qualquer etapa."),
    ("configure", "Configurações do KDE",
     "Em “Consulte também” há um atalho para as Configurações do Sistema original, se precisar."),
)
QUICK = (
    ("Aparência", "cat:aparencia", ("preferences-desktop-theme", "preferences-desktop-color")),
    ("Rede e Internet", "cat:rede", ("preferences-system-network", "network-wired")),
    ("Som e hardware", "cat:hardware", ("preferences-desktop-peripherals", "audio-card")),
    ("Contas de Usuário", "cat:contas", ("system-users", "preferences-system-users")),
    ("Data, hora e idioma", "cat:relogio", ("preferences-system-time", "preferences-desktop-locale")),
    ("Sistema e Segurança", "cat:sistema", ("security-high", "preferences-system")),
)


class SystemPage(PageBase):
    def __init__(self, win):
        super().__init__(win)
        self.v.addWidget(Heading("Configure seu sistema", 1.6))
        row, col = self.section(
            ("preferences-system", "configure"), "Painel de Controle",
            "É aqui que você ajusta o computador: aparência, rede, som, teclado, contas e muito mais. "
            "Ele reúne as configurações do KDE em categorias fáceis de achar, com o mesmo tema e os "
            "mesmos ícones que você escolheu.")
        btns = QHBoxLayout()
        b = QPushButton("Abrir o Painel de Controle")
        b.setDefault(True)
        b.clicked.connect(lambda: util.launch(util.painel_argv()))
        btns.addWidget(b)
        btns.addStretch(1)
        col.addLayout(btns)
        self.v.addLayout(row)
        self.v.addWidget(hline())

        tips = QVBoxLayout()
        tips.setSpacing(12)
        self.v.addLayout(tips)
        tips.addWidget(bold_label("Como ele funciona", 1.1))
        for icon, title, text in TIPS:
            r = QHBoxLayout()
            r.setSpacing(14)
            r.addWidget(IconLabel(theme.icon((icon,), fallback=("preferences-system",)), 24), 0, _A.AlignTop)
            c = QVBoxLayout()
            c.setSpacing(1)
            c.addWidget(bold_label(title, 1.0))
            c.addWidget(text_label(text))
            r.addLayout(c, 1)
            tips.addLayout(r)
        self.v.addWidget(hline())

        quick = QVBoxLayout()
        quick.setSpacing(2)
        self.v.addLayout(quick)
        quick.addWidget(bold_label("Ir direto para…", 1.1))
        quick.addSpacing(4)
        for label, loc, icons in QUICK:
            tile = Tile(theme.icon(icons), esc(label), 24, rich=True)
            tile.clicked.connect(lambda _=None, g=loc: util.launch(util.painel_argv("--go", g)))
            quick.addWidget(tile)
        self.v.addStretch(1)


# ---- 5. Instalar drivers ------------------------------------------------
class ScanThread(QThread):
    done = pyqtSignal(list)

    def run(self):
        try:
            rows = drivers.scan()
        except Exception:  # a busca nunca deve derrubar a janela
            rows = []
        self.done.emit(rows)


class DriverRow(QFrame):
    def __init__(self, row, on_install, parent=None):
        super().__init__(parent)
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setBackgroundRole(_R.Base)
        self.setAutoFillBackground(True)
        h = QHBoxLayout(self)
        h.setContentsMargins(14, 10, 14, 10)
        h.setSpacing(14)
        icons = {"gpu": ("video-display", "preferences-desktop-display"),
                 "net": ("network-wireless", "network-wired"),
                 "extra": ("cpu", "preferences-desktop-peripherals")}[row.kind]
        h.addWidget(IconLabel(theme.icon(icons), 32), 0, _A.AlignTop)
        col = QVBoxLayout()
        col.setSpacing(2)
        col.addWidget(bold_label(row.title, 1.0))
        col.addWidget(text_label(row.detail))
        if row.note:
            col.addWidget(text_label(row.note, muted=True))
        h.addLayout(col, 1)
        if row.status == "ok":
            ok = QLabel("✔ Tudo certo")
            h.addWidget(ok, 0, _A.AlignVCenter)
        elif row.status == "action":
            self.button = QPushButton("Instalar")
            self.button.clicked.connect(lambda: on_install(row))
            self.button.setEnabled(drivers.can_install())
            h.addWidget(self.button, 0, _A.AlignVCenter)


class DriversPage(PageBase):
    def __init__(self, win):
        super().__init__(win)
        self._thread = None
        self._proc = None
        self.v.addWidget(Heading("Instalar drivers", 1.6))
        row, col = self.section(
            ("cpu", "hwinfo", "preferences-desktop-peripherals"), "Drivers e firmware",
            "Quase tudo funciona sozinho com os drivers do kernel. Aqui procuramos as placas de vídeo e de rede "
            "do seu computador e mostramos o que vale instalar, como o driver da NVIDIA. Nada é instalado "
            "sem você clicar.")
        btns = QHBoxLayout()
        self.btn_scan = QPushButton("Procurar de novo")
        self.btn_scan.clicked.connect(self.scan)
        btns.addWidget(self.btn_scan)
        btns.addStretch(1)
        col.addLayout(btns)
        self.v.addLayout(row)
        self.v.addWidget(hline())

        self.status = text_label("")
        self.v.addWidget(self.status)
        self.rows = QVBoxLayout()
        self.rows.setSpacing(8)
        self.v.addLayout(self.rows)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(2000)
        self.log.setFont(QFont("monospace"))
        self.log.setMinimumHeight(150)
        self.log.hide()
        self.v.addWidget(self.log)
        self.v.addStretch(1)

    def on_show(self):
        if not self._shown:
            self._shown = True
            self.scan()

    def _clear_rows(self):
        while self.rows.count():
            item = self.rows.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    def scan(self):
        if self._thread is not None and self._thread.isRunning():
            return
        self._clear_rows()
        self.btn_scan.setEnabled(False)
        self.status.setText("Procurando drivers…")
        self._thread = ScanThread(self)
        self._thread.done.connect(self._scan_done)
        self._thread.start()

    def _scan_done(self, rows):
        self.btn_scan.setEnabled(self._proc is None)
        self._clear_rows()
        if not rows:
            self.status.setText("Não encontrei placas de vídeo ou de rede para verificar.")
            return
        todo = [r for r in rows if r.status == "action"]
        if not todo:
            msg = "Seus dispositivos estão usando drivers que funcionam. Não há nada para instalar."
        elif len(todo) == 1:
            msg = "Encontrei 1 sugestão de instalação."
        else:
            msg = f"Encontrei {len(todo)} sugestões de instalação."
        self.status.setText(msg)
        for r in rows:
            self.rows.addWidget(DriverRow(r, self._install))

    def _install(self, row):
        if self._proc is not None:
            return
        pkgs = ", ".join(row.packages)
        ans = QMessageBox.question(
            self, "Instalar drivers",
            f"Instalar: {pkgs}\n\nO sistema vai pedir a senha de administrador. "
            "Depois da instalação, talvez seja preciso reiniciar o computador.")
        if ans != QMessageBox.StandardButton.Yes:
            return
        argv = drivers.install_argv(row.packages)
        self.log.clear()
        self.log.show()
        self.log.appendPlainText("$ " + " ".join(argv))
        self.btn_scan.setEnabled(False)
        proc = QProcess(self)
        proc.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        proc.readyRead.connect(lambda: self.log.appendPlainText(bytes(proc.readAll()).decode(errors="replace").rstrip()))
        proc.finished.connect(lambda code, _s: self._install_done(code))
        proc.errorOccurred.connect(lambda _e: self._install_failed())
        self._proc = proc
        proc.start(argv[0], argv[1:])

    def _install_failed(self):
        if self._proc is not None:
            self.log.appendPlainText("Não foi possível iniciar a instalação (o pkexec está instalado?).")
            self._proc = None
            self.btn_scan.setEnabled(True)

    def _install_done(self, code):
        if self._proc is None:
            return
        self._proc = None
        if code == 0:
            self.log.appendPlainText("\nConcluído. Reinicie o computador se o driver for de vídeo.")
        else:
            self.log.appendPlainText(f"\nA instalação terminou com erro (código {code}).")
        self.btn_scan.setEnabled(True)
        self.scan()
