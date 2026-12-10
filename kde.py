"""Tema e cor de destaque do Plasma, via as ferramentas do próprio KDE."""
import re

from . import util

DEMO = False

# (chave, rótulo, id do tema global, tipo da miniatura)
THEMES = (
    ("claro", "Claro", "org.kde.breeze.desktop", "light"),
    ("escuro", "Escuro", "org.kde.breezedark.desktop", "dark"),
    ("crepusculo", "Crepúsculo", "org.kde.breezetwilight.desktop", "twilight"),
)

ACCENTS = (
    ("Azul", "#3daee9"), ("Verde", "#27ae60"), ("Verde-água", "#16a085"),
    ("Amarelo", "#d9a40c"), ("Laranja", "#f67400"), ("Vermelho", "#da4453"),
    ("Rosa", "#e0457b"), ("Roxo", "#9b59b6"), ("Marrom", "#a0785a"), ("Cinza", "#7f8c8d"),
)


def tools_available() -> bool:
    return DEMO or util.have("plasma-apply-lookandfeel")


def available_themes():
    """Conjunto de ids de temas disponíveis, ou None se as ferramentas do Plasma não existem."""
    if DEMO:
        return {t[2] for t in THEMES}
    if not util.have("plasma-apply-lookandfeel"):
        return None
    ok, out = util.run(["plasma-apply-lookandfeel", "--list"])
    if not ok or not out:
        return {t[2] for t in THEMES[:2]}  # não deu para listar: assume claro/escuro
    return {tid for _k, _l, tid, _m in THEMES if tid in out or tid.removesuffix(".desktop") in out}


def current_theme() -> str:
    if DEMO:
        return "org.kde.breeze.desktop"
    for tool in ("kreadconfig6", "kreadconfig5"):
        if util.have(tool):
            ok, out = util.run([tool, "--file", "kdeglobals", "--group", "KDE", "--key", "LookAndFeelPackage"])
            return out.strip() if ok else ""
    return ""


def current_accent() -> str:
    """Cor de destaque atual em #rrggbb, ou ''."""
    if DEMO:
        return "#3daee9"
    if not util.have("kreadconfig6"):
        return ""
    ok, out = util.run(["kreadconfig6", "--file", "kdeglobals", "--group", "General", "--key", "AccentColor"])
    m = re.fullmatch(r"\s*(\d+),(\d+),(\d+)\s*", out) if ok else None
    if not m:
        return ""
    r, g, b = (min(255, int(x)) for x in m.groups())
    return f"#{r:02x}{g:02x}{b:02x}"


def theme_argv(theme_id: str):
    return ["true"] if DEMO else ["plasma-apply-lookandfeel", "-a", theme_id]


def accent_argv(hex_color: str):
    return ["true"] if DEMO else ["plasma-apply-colorscheme", "--accent-color", hex_color]
