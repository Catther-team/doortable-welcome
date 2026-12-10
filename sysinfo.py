"""Informações básicas do computador para a página "Sistema" (tudo lido do sistema real)."""
import getpass
import os
import platform
import re
import shutil
import socket
import subprocess


def _pt_num(x: float, digits: int = 1) -> str:
    return f"{x:.{digits}f}".replace(".", ",")


def os_release() -> dict:
    data = {}
    for path in ("/etc/os-release", "/usr/lib/os-release"):
        try:
            with open(path, encoding="utf-8") as fh:
                for line in fh:
                    if "=" in line and not line.startswith("#"):
                        k, v = line.rstrip("\n").split("=", 1)
                        data[k] = v.strip().strip('"')
            break
        except OSError:
            continue
    return data


def cpu_name() -> str:
    name, threads = "", 0
    try:
        with open("/proc/cpuinfo", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                key, _, val = line.partition(":")
                key = key.strip().lower()
                if key == "processor":
                    threads += 1
                elif key in ("model name", "hardware", "cpu model") and not name:
                    name = " ".join(val.split())
    except OSError:
        pass
    name = name or platform.processor() or "Não disponível"
    return f"{name} ({threads} thread{'s' if threads != 1 else ''})" if threads else name


def mem_total() -> str:
    try:
        with open("/proc/meminfo", encoding="utf-8") as fh:
            for line in fh:
                if line.startswith("MemTotal:"):
                    kb = int(line.split()[1])
                    return f"{_pt_num(kb / 1024 / 1024)} GB"
    except (OSError, ValueError):
        pass
    return "Não disponível"


def uptime() -> str:
    try:
        with open("/proc/uptime", encoding="utf-8") as fh:
            secs = int(float(fh.read().split()[0]))
    except (OSError, ValueError):
        return "Não disponível"
    d, rem = divmod(secs, 86400)
    h, rem = divmod(rem, 3600)
    m = rem // 60
    parts = []
    if d:
        parts.append(f"{d} d")
    if d or h:
        parts.append(f"{h} h")
    parts.append(f"{m} min")
    return " ".join(parts)


def plasma_version() -> str:
    exe = shutil.which("plasmashell")
    if not exe:
        return ""
    try:
        out = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=3).stdout
        m = re.search(r"\d+(?:\.\d+)+", out)
        return m.group(0) if m else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def desktop_name() -> str:
    cur = os.environ.get("XDG_CURRENT_DESKTOP", "")
    ver = plasma_version()
    if "KDE" in cur.upper() or ver:
        return f"KDE Plasma {ver}".strip()
    return cur or "Não disponível"


def session_type() -> str:
    t = os.environ.get("XDG_SESSION_TYPE", "").lower()
    return {"wayland": "Wayland", "x11": "X11"}.get(t, t.upper() or "Não disponível")


def collect() -> dict:
    osr = os_release()
    bits = "64" if platform.machine().lower() in ("x86_64", "amd64", "aarch64", "arm64") else "32"
    return {
        "logo": osr.get("LOGO", ""),
        "id": osr.get("ID", ""),
        "sections": [
            ("Edição do sistema", [
                ("Distribuição", osr.get("PRETTY_NAME") or platform.system()),
                ("Ambiente de trabalho", desktop_name()),
                ("Servidor gráfico", session_type()),
                ("Kernel", platform.release()),
            ]),
            ("Sistema", [
                ("Processador", cpu_name()),
                ("Memória instalada (RAM)", mem_total()),
                ("Tipo de sistema", f"Sistema operacional de {bits} bits ({platform.machine()})"),
                ("Tempo de atividade", uptime()),
            ]),
            ("Nome do computador", [
                ("Nome do computador", socket.gethostname()),
                ("Usuário atual", getpass.getuser()),
            ]),
        ],
    }
