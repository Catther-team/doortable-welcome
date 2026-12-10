"""Procura drivers para o hardware da pessoa (Debian/apt).

Nada é instalado sozinho: a busca só lê o hardware e sugere pacotes; a instalação
só acontece quando a pessoa clica em "Instalar" (e confirma a senha no pkexec).
"""
import os
import re
import shlex
from dataclasses import dataclass, field
from pathlib import Path

from . import util

DEMO = False
SYSFS_PCI = "/sys/bus/pci/devices"

VENDOR_NVIDIA, VENDOR_AMD, VENDOR_INTEL = 0x10DE, 0x1002, 0x8086

# Firmware que costuma faltar quando uma placa de rede aparece sem driver.
NET_FIRMWARE = {
    0x8086: "firmware-iwlwifi",
    0x10EC: "firmware-realtek",
    0x14E4: "firmware-brcm80211",
    0x168C: "firmware-atheros",
    0x14C3: "firmware-misc-nonfree",
}


@dataclass
class Device:
    slot: str
    vendor: int
    device: int
    cls: int            # classe PCI de 16 bits (0x0300 = vídeo, 0x0280 = Wi-Fi...)
    driver: str
    name: str


@dataclass
class Row:
    kind: str                       # "gpu" | "net" | "extra"
    title: str
    detail: str
    status: str                     # "ok" | "action" | "info"
    packages: list = field(default_factory=list)
    note: str = ""


# ---- hardware -----------------------------------------------------------
def _read_hex(path: Path):
    try:
        return int(path.read_text().strip(), 16)
    except (OSError, ValueError):
        return None


def _lspci_names(run=util.run) -> dict:
    """slot curto -> 'Fabricante Modelo' (se o lspci existir)."""
    if not util.have("lspci"):
        return {}
    ok, out = run(["lspci", "-mm"])
    names = {}
    if not ok:
        return names
    for line in out.splitlines():
        try:
            parts = shlex.split(line)
        except ValueError:
            continue
        if len(parts) >= 4:
            names[parts[0]] = f"{parts[2]} {parts[3]}"
    return names


def pci_devices(root: str = SYSFS_PCI, run=util.run):
    names = _lspci_names(run)
    devices = []
    base = Path(root)
    if not base.is_dir():
        return devices
    for d in sorted(base.iterdir()):
        vendor, device, cls = (_read_hex(d / n) for n in ("vendor", "device", "class"))
        if None in (vendor, device, cls):
            continue
        drv_link = d / "driver"
        driver = os.path.basename(os.readlink(drv_link)) if drv_link.is_symlink() else ""
        slot = d.name
        short = slot[5:] if slot.startswith("0000:") else slot
        name = names.get(short) or f"Dispositivo PCI [{vendor:04x}:{device:04x}]"
        devices.append(Device(slot, vendor, device, cls >> 8, driver, name))
    return devices


# ---- pacotes ------------------------------------------------------------
def pkg_state(pkg: str, run=util.run) -> str:
    """'installed' | 'available' | 'unavailable' | 'unknown'."""
    if not util.have("dpkg-query"):
        return "unknown"
    ok, out = run(["dpkg-query", "-W", "-f=${Status}", pkg])
    if ok and "install ok installed" in out:
        return "installed"
    if not util.have("apt-cache"):
        return "unknown"
    ok, out = run(["apt-cache", "policy", pkg])
    m = re.search(r"Candidate:\s*(\S+)", out)
    return "available" if (m and m.group(1) != "(none)") else "unavailable"


def nvidia_package(run=util.run) -> str:
    if util.have("nvidia-detect"):
        ok, out = run(["nvidia-detect"])
        m = re.search(r"install the\s+(\S+)\s+package", out)
        if m:
            return m.group(1)
    return "nvidia-driver"


def isenkram_packages(run=util.run):
    """Sugestões do isenkram (ferramenta do Debian que liga hardware a pacotes), se existir."""
    if not util.have("isenkram-lookup"):
        return []
    ok, out = run(["isenkram-lookup"], timeout=30)
    if not ok:
        return []
    return [ln.strip() for ln in out.splitlines() if re.fullmatch(r"[a-z0-9][a-z0-9+.\-]+", ln.strip())]


# ---- regras -------------------------------------------------------------
def _package_row(kind, title, detail, pkg, state, base_note=""):
    """Linha para um dispositivo que precisa de um pacote."""
    if state == "installed":
        return Row(kind, title, detail, "info", [pkg],
                   f"O pacote {pkg} já está instalado. Se ainda não funciona, reinicie o computador.")
    if state == "available":
        return Row(kind, title, detail, "action", [pkg], base_note or f"Recomendado: {pkg}")
    if state == "unavailable":
        return Row(kind, title, detail, "info", [pkg],
                   f"Recomendado: {pkg}, mas ele não está nos repositórios ativos. No Debian, ative "
                   "os componentes contrib, non-free e non-free-firmware e atualize a lista de pacotes.")
    return Row(kind, title, detail, "info", [pkg], f"Recomendado: {pkg}")


def build_rows(devices, run=util.run, state=None):
    state = state or (lambda p: pkg_state(p, run))
    rows, seen_pkgs = [], set()
    for d in devices:
        major = d.cls >> 8
        if major == 0x03:  # vídeo
            if d.vendor == VENDOR_NVIDIA:
                pkg = nvidia_package(run)
                st = state(pkg)
                if d.driver == "nvidia":
                    rows.append(Row("gpu", d.name, "Em uso: driver proprietário da NVIDIA", "ok"))
                elif st == "installed":
                    rows.append(Row("gpu", d.name, f"Em uso: {d.driver or 'nenhum'}", "info", [pkg],
                                    f"O driver {pkg} está instalado. Reinicie o computador para usá-lo."))
                else:
                    row = _package_row("gpu", d.name, f"Em uso: {d.driver or 'nenhum'}", pkg, st,
                                       f"Para jogos e aceleração completa, instale o {pkg}. Depois reinicie.")
                    rows.append(row)
                seen_pkgs.add(pkg)
            elif d.vendor == VENDOR_AMD:
                pkg = "firmware-amd-graphics"
                st = state(pkg)
                if st == "installed":
                    rows.append(Row("gpu", d.name, f"Em uso: {d.driver or 'nenhum'}", "ok"))
                else:
                    rows.append(_package_row("gpu", d.name, f"Em uso: {d.driver or 'nenhum'}", pkg, st,
                                             "O firmware da AMD melhora a estabilidade e o desempenho do vídeo."))
                seen_pkgs.add(pkg)
            else:
                rows.append(Row("gpu", d.name, f"Em uso: {d.driver or 'nenhum'}", "ok"))
        elif major == 0x02:  # rede
            if d.driver:
                rows.append(Row("net", d.name, f"Em uso: {d.driver}", "ok"))
            else:
                pkg = NET_FIRMWARE.get(d.vendor)
                if pkg:
                    rows.append(_package_row("net", d.name, "Sem driver carregado", pkg, state(pkg),
                                             f"Esta placa precisa de firmware: instale o {pkg}."))
                    seen_pkgs.add(pkg)
                else:
                    rows.append(Row("net", d.name, "Sem driver carregado", "info", [],
                                    "Não encontrei um pacote conhecido para esta placa."))
    for pkg in isenkram_packages(run):
        if pkg in seen_pkgs:
            continue
        seen_pkgs.add(pkg)
        st = state(pkg)
        if st != "installed":
            rows.append(_package_row("extra", "Hardware detectado", "Sugestão do isenkram", pkg, st))
    return rows


def scan():
    """Procura drivers. Em modo demonstração devolve exemplos fixos (só para ver a tela)."""
    if DEMO:
        return [
            Row("gpu", "NVIDIA Corporation GeForce GTX 1650", "Em uso: nouveau", "action",
                ["nvidia-driver"], "Para jogos e aceleração completa, instale o nvidia-driver. Depois reinicie."),
            Row("net", "Intel Corporation Wi-Fi 6 AX200", "Sem driver carregado", "action",
                ["firmware-iwlwifi"], "Esta placa precisa de firmware: instale o firmware-iwlwifi."),
            Row("net", "Realtek Semiconductor RTL8111 Gigabit Ethernet", "Em uso: r8169", "ok"),
            Row("gpu", "Intel Corporation UHD Graphics 630", "Em uso: i915", "ok"),
        ]
    return build_rows(pci_devices())


def install_argv(packages):
    if DEMO:
        return ["sh", "-c", "echo 'Modo demonstração: nada foi instalado.'"]
    return ["pkexec", "env", "DEBIAN_FRONTEND=noninteractive", "apt-get", "install", "-y", *packages]


def can_install() -> bool:
    return DEMO or (util.have("pkexec") and util.have("apt-get"))
