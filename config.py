"""Configurações do usuário e identidade (branding) definida pela distribuição."""
import configparser
import os
import pwd
from pathlib import Path


def _user_conf() -> Path:
    base = os.environ.get("BOAS_VINDAS_CONFIG_DIR")
    if base:
        return Path(base) / "boas-vindas.conf"
    xdg = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(xdg) / "boas-vindas" / "boas-vindas.conf"


def _system_conf() -> Path:
    return Path(os.environ.get("BOAS_VINDAS_SYSTEM_CONF", "/etc/boas-vindas/boas-vindas.conf"))


def _read(path: Path) -> configparser.ConfigParser:
    cp = configparser.ConfigParser(interpolation=None)
    try:
        cp.read(path, encoding="utf-8")
    except (OSError, configparser.Error):
        pass
    return cp


def show_at_start() -> bool:
    try:
        return _read(_user_conf()).getboolean("Geral", "mostrar_ao_iniciar", fallback=True)
    except ValueError:
        return True


def set_show_at_start(value: bool) -> None:
    path = _user_conf()
    cp = _read(path)
    if not cp.has_section("Geral"):
        cp.add_section("Geral")
    cp.set("Geral", "mostrar_ao_iniciar", "true" if value else "false")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            cp.write(fh)
    except OSError:
        pass


def branding() -> dict:
    """Textos opcionais da distro: nome, texto, logo (nome de ícone), site, site_texto."""
    cp = _read(_system_conf())
    out = {}
    if cp.has_section("Boas-vindas"):
        for key in ("nome", "texto", "logo", "site", "site_texto"):
            val = cp.get("Boas-vindas", key, fallback="").strip()
            if val:
                out[key] = val
    return out


def user_display_name() -> str:
    try:
        pw = pwd.getpwuid(os.getuid())
        real = pw.pw_gecos.split(",")[0].strip()
        return real or pw.pw_name.capitalize()
    except KeyError:
        return os.environ.get("USER", "").capitalize() or "você"
