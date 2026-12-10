"""Utilitários: rodar comandos e abrir programas."""
import os
import shutil
import subprocess
import sys


def have(cmd: str) -> bool:
    return shutil.which(cmd) is not None


def run(argv, timeout: int = 15):
    """Roda um comando e devolve (ok, saída). Nunca levanta exceção."""
    try:
        p = subprocess.run(list(argv), capture_output=True, text=True, timeout=timeout)
        return p.returncode == 0, ((p.stdout or "") + (p.stderr or "")).strip()
    except (OSError, subprocess.SubprocessError) as exc:
        return False, str(exc)


def launch(argv) -> bool:
    """Abre um programa separado do Boas-vindas (continua aberto se ele fechar)."""
    try:
        subprocess.Popen(list(argv), start_new_session=True, stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         env=os.environ.copy())
        return True
    except OSError:
        return False


def painel_argv(*args):
    """Comando para abrir o Painel de Controle (mesmo Python, mesmo ambiente)."""
    return [sys.executable, "-m", "painel_controle", *args]
