"""Foto do perfil: salva em ~/.face.icon (lida pelo KDE e pelo SDDM) e avisa o AccountsService."""
import os
import tempfile
from pathlib import Path

from PyQt6.QtCore import QRect, Qt
from PyQt6.QtGui import QImage

from . import util

SIZE = 256


def face_path() -> Path:
    return Path(os.environ.get("BOAS_VINDAS_HOME", str(Path.home()))) / ".face.icon"


def current_path():
    home = face_path().parent
    candidates = [face_path(), home / ".face"]
    try:
        candidates.append(Path("/var/lib/AccountsService/icons") / os.getlogin())
    except OSError:
        pass
    for p in candidates:
        try:
            if p.is_file():
                return p
        except OSError:
            continue
    return None


def _accounts_service(path: Path) -> None:
    """Melhor esforço: registra a foto no AccountsService (tela de login). Falhar não é problema."""
    if not util.have("busctl"):
        return
    util.run(["busctl", "--system", "call", "org.freedesktop.Accounts",
              f"/org/freedesktop/Accounts/User{os.getuid()}", "org.freedesktop.Accounts.User",
              "SetIconFile", "s", str(path)], timeout=6)


def set_avatar(src: str):
    """Recorta no centro (quadrado), reduz e salva. Devolve (ok, mensagem)."""
    img = QImage(src)
    if img.isNull():
        return False, "Não consegui abrir essa imagem."
    side = min(img.width(), img.height())
    img = img.copy(QRect((img.width() - side) // 2, (img.height() - side) // 2, side, side))
    img = img.scaled(SIZE, SIZE, Qt.AspectRatioMode.IgnoreAspectRatio,
                     Qt.TransformationMode.SmoothTransformation)
    dest = face_path()
    try:
        fd, tmp = tempfile.mkstemp(dir=str(dest.parent), prefix=".face-", suffix=".png")
        os.close(fd)
        if not img.save(tmp, "PNG"):
            os.unlink(tmp)
            return False, "Não consegui salvar a foto."
        os.chmod(tmp, 0o644)
        os.replace(tmp, dest)
    except OSError as exc:
        return False, f"Não consegui salvar a foto: {exc}"
    _accounts_service(dest)
    return True, "Foto atualizada. Ela aparece na tela de login e no menu."


def remove_avatar():
    try:
        face_path().unlink()
    except FileNotFoundError:
        pass
    except OSError as exc:
        return False, f"Não consegui remover a foto: {exc}"
    return True, "Foto removida."
