"""Descobre quais módulos do KDE existem e abre-os (kcmshell6 / programas)."""
import glob
import os
import re
import shutil
import subprocess
from pathlib import Path

_PLUGIN_GLOBS = (
    "/usr/lib/*/qt6/plugins/plasma/kcms",
    "/usr/lib/qt6/plugins/plasma/kcms",
    "/usr/lib64/qt6/plugins/plasma/kcms",
    "/usr/local/lib/*/qt6/plugins/plasma/kcms",
)
_DESKTOP_DIRS = (
    "/usr/share/applications",
    "/usr/local/share/applications",
    "/usr/share/kservices6",
)


class Backend:
    def __init__(self, assume_available: bool = False):
        self.assume_available = assume_available
        self.kcmshell = shutil.which("kcmshell6")
        self.systemsettings = shutil.which("systemsettings") or shutil.which("systemsettings6")
        self.modules = None if assume_available else self._detect()
        self._cache = {}

    # ---- detecção -------------------------------------------------------
    def _detect(self):
        """Conjunto de ids de módulos instalados, ou None se não deu para saber."""
        ids = set()
        if self.kcmshell:
            try:
                out = subprocess.run([self.kcmshell, "--list"], capture_output=True,
                                     text=True, timeout=8).stdout
                for line in out.splitlines():
                    m = re.match(r"^\s*([A-Za-z0-9_.+\-]+)\s*(?:-|$)", line)
                    if m:
                        ids.add(m.group(1))
            except (OSError, subprocess.SubprocessError):
                pass
        for pattern in _PLUGIN_GLOBS:
            for base in glob.glob(pattern):
                for p in Path(base).rglob("*.so"):
                    ids.add(p.stem)
        for d in _DESKTOP_DIRS:
            for p in Path(d).glob("kcm_*.desktop"):
                ids.add(p.stem)
        return ids or None

    @property
    def has_launcher(self) -> bool:
        return bool(self.kcmshell or self.systemsettings or self.assume_available)

    def has_module(self, mid: str) -> bool:
        if not (self.kcmshell or self.systemsettings or self.assume_available):
            return False
        if self.modules is None:      # não deu para listar: confia e deixa abrir
            return True
        return mid in self.modules

    # ---- resolução e execução ------------------------------------------
    def resolve(self, task):
        """argv pronto para a tarefa, ou None se nada disso existe aqui."""
        key = id(task)
        if key in self._cache:
            return self._cache[key]
        argv = None
        if task.page:
            argv = ("page", task.page)
        else:
            for mid in task.kcm:
                if self.has_module(mid):
                    launcher = self.kcmshell or self.systemsettings or "kcmshell6"
                    argv = (launcher, mid)
                    break
            if argv is None:
                for cmd in task.cmd:
                    exe = shutil.which(cmd[0])
                    if exe or self.assume_available:
                        argv = (exe or cmd[0],) + tuple(cmd[1:])
                        break
        self._cache[key] = argv
        return argv

    def available(self, task) -> bool:
        return self.resolve(task) is not None

    @staticmethod
    def run(argv) -> bool:
        try:
            subprocess.Popen(list(argv), start_new_session=True,
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL, env=os.environ.copy())
            return True
        except OSError:
            return False
