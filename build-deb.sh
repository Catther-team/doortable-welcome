#!/bin/sh
# Gera dist/painel-controle_<versão>_all.deb e dist/boas-vindas_<versão>_all.deb
# (sem precisar de debhelper). Uso: ./build-deb.sh
#   MAINTAINER="Seu Nome <voce@email>" ./build-deb.sh     troca o campo de mantenedor
set -e
VERSION="${VERSION:-0.1.0-1}"
MAINTAINER="${MAINTAINER:-Mantenedor do projeto <mantenedor@example.invalid>}"
DIR="$(cd "$(dirname "$0")" && pwd)"
OUT="$DIR/dist"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
install -d "$OUT"

# ---- funções comuns ----------------------------------------------------
new_tree() {  # $1 = pacote
    PKG="$1"
    B="$WORK/${PKG}_${VERSION}_all"
    install -d -m 755 "$B/DEBIAN" "$B/usr/bin" "$B/usr/share/applications" "$B/usr/share/doc/$PKG"
}
add_code() {  # $1 = pasta do módulo Python
    install -d -m 755 "$B/usr/share/$PKG"
    cp -r "$DIR/$1" "$B/usr/share/$PKG/"
    find "$B" -name '__pycache__' -type d -prune -exec rm -rf {} +
    find "$B/usr/share/$PKG" -type d -exec chmod 755 {} +
    find "$B/usr/share/$PKG" -type f -exec chmod 644 {} +
}
add_docs() {
    install -m 644 "$DIR/README.md" "$B/usr/share/doc/$PKG/README.md"
    cat > "$B/usr/share/doc/$PKG/copyright" <<EOF
Pacote: $PKG
Autoria: código e documentação escritos por IA (Claude, da Anthropic), a partir de
pedidos e revisões de uma pessoa.
Licença: AINDA NÃO DEFINIDA pelo autor. Defina uma licença antes de publicar ou redistribuir.
EOF
    chmod 644 "$B/usr/share/doc/$PKG/copyright"
    {
      printf '%s (%s) unstable; urgency=low\n\n' "$PKG" "$VERSION"
      printf '  * Primeira versão (escrita por IA).\n\n'
      printf ' -- %s  %s\n' "$MAINTAINER" "$(date -R)"
    } | gzip -9n > "$B/usr/share/doc/$PKG/changelog.Debian.gz"
    chmod 644 "$B/usr/share/doc/$PKG/changelog.Debian.gz"
}
write_control() {  # lê os campos extras da entrada padrão
    SIZE="$(du -sk --exclude=DEBIAN "$B" | cut -f1)"
    {
      printf 'Package: %s\nVersion: %s\nSection: kde\nPriority: optional\nArchitecture: all\n' "$PKG" "$VERSION"
      printf 'Installed-Size: %s\nMaintainer: %s\n' "$SIZE" "$MAINTAINER"
      cat
    } > "$B/DEBIAN/control"
}
build() {
    dpkg-deb --root-owner-group --build "$B" "$OUT/${PKG}_${VERSION}_all.deb" >/dev/null
    echo "Gerado: $OUT/${PKG}_${VERSION}_all.deb"
}

# ---- painel-controle ---------------------------------------------------
new_tree painel-controle
add_code painel_controle
cat > "$B/usr/bin/painel-de-controle" <<'EOF'
#!/bin/sh
PYTHONPATH="/usr/share/painel-controle${PYTHONPATH:+:$PYTHONPATH}" exec python3 -m painel_controle "$@"
EOF
chmod 755 "$B/usr/bin/painel-de-controle"
install -m 644 "$DIR/data/painel-controle.desktop" "$B/usr/share/applications/painel-controle.desktop"
add_docs
cat > "$B/DEBIAN/postinst" <<'EOF'
#!/bin/sh
set -e
if [ "$1" = "configure" ]; then
    python3 -m compileall -q /usr/share/painel-controle >/dev/null 2>&1 || true
fi
exit 0
EOF
cat > "$B/DEBIAN/prerm" <<'EOF'
#!/bin/sh
set -e
find /usr/share/painel-controle -name '__pycache__' -type d -prune -exec rm -rf {} + 2>/dev/null || true
exit 0
EOF
chmod 755 "$B/DEBIAN/postinst" "$B/DEBIAN/prerm"
write_control <<'EOF'
Depends: python3 (>= 3.9), python3-pyqt6, kde-cli-tools
Recommends: plasma-desktop, systemsettings, kinfocenter
Suggests: plasma-discover, plasma-nm, bluedevil, print-manager, plasma-firewall | gufw, kde-config-sddm, plasma-systemmonitor, ksystemlog, kwalletmanager, timeshift
Description: Painel de Controle para o KDE Plasma, inspirado no do Windows 7
 Alternativa ao Configurações do Sistema do KDE com categorias, itens e
 tarefas, visão de ícones grandes/pequenos, barra de endereço e busca.
 Acompanha o tema, as cores e os ícones do KDE e abre os módulos reais
 do KDE (kcmshell6).
 .
 Projeto escrito por IA (Claude, da Anthropic) e ainda pouco testado.
EOF
build

# ---- boas-vindas -------------------------------------------------------
new_tree boas-vindas
add_code boas_vindas
cat > "$B/usr/bin/boas-vindas" <<'EOF'
#!/bin/sh
PYTHONPATH="/usr/share/boas-vindas:/usr/share/painel-controle${PYTHONPATH:+:$PYTHONPATH}" exec python3 -m boas_vindas "$@"
EOF
chmod 755 "$B/usr/bin/boas-vindas"
install -m 644 "$DIR/data/boas-vindas.desktop" "$B/usr/share/applications/boas-vindas.desktop"
install -d -m 755 "$B/etc/xdg/autostart" "$B/etc/boas-vindas"
install -m 644 "$DIR/data/boas-vindas-autostart.desktop" "$B/etc/xdg/autostart/boas-vindas.desktop"
install -m 644 "$DIR/data/boas-vindas.conf" "$B/etc/boas-vindas/boas-vindas.conf"
printf '%s\n' /etc/boas-vindas/boas-vindas.conf /etc/xdg/autostart/boas-vindas.desktop > "$B/DEBIAN/conffiles"
# Substitui o Boas-vindas do KDE (plasma-welcome): os arquivos dele são desviados (dpkg-divert)
# e trocados por entradas escondidas; ao remover este pacote, tudo volta ao normal.
install -m 644 "$DIR/data/kde-welcome-stub.desktop" "$B/etc/xdg/autostart/org.kde.plasma-welcome.desktop"
install -m 644 "$DIR/data/kde-welcome-stub.desktop" "$B/usr/share/applications/org.kde.plasma-welcome.desktop"
add_docs
cat > "$B/DEBIAN/preinst" <<'EOF'
#!/bin/sh
set -e
DIVERTS="/etc/xdg/autostart/org.kde.plasma-welcome.desktop /usr/share/applications/org.kde.plasma-welcome.desktop"
case "$1" in
    install|upgrade)
        for f in $DIVERTS; do
            if [ -z "$(dpkg-divert --listpackage "$f")" ]; then
                dpkg-divert --package boas-vindas --quiet --add --rename --divert "$f.distrib" "$f"
            fi
        done
        ;;
esac
exit 0
EOF
cat > "$B/DEBIAN/postinst" <<'EOF'
#!/bin/sh
set -e
if [ "$1" = "configure" ]; then
    python3 -m compileall -q /usr/share/boas-vindas >/dev/null 2>&1 || true
fi
exit 0
EOF
cat > "$B/DEBIAN/prerm" <<'EOF'
#!/bin/sh
set -e
find /usr/share/boas-vindas -name '__pycache__' -type d -prune -exec rm -rf {} + 2>/dev/null || true
exit 0
EOF
cat > "$B/DEBIAN/postrm" <<'EOF'
#!/bin/sh
set -e
DIVERTS="/etc/xdg/autostart/org.kde.plasma-welcome.desktop /usr/share/applications/org.kde.plasma-welcome.desktop"
case "$1" in
    remove|abort-install|disappear)
        for f in $DIVERTS; do
            if [ "$(dpkg-divert --listpackage "$f")" = "boas-vindas" ]; then
                dpkg-divert --package boas-vindas --quiet --remove --rename "$f"
            fi
        done
        ;;
esac
exit 0
EOF
chmod 755 "$B/DEBIAN/preinst" "$B/DEBIAN/postinst" "$B/DEBIAN/prerm" "$B/DEBIAN/postrm"
write_control <<EOF
Depends: python3 (>= 3.9), python3-pyqt6, painel-controle (>= 0.1.0)
Recommends: plasma-workspace, plasma-discover, pkexec | policykit-1, pciutils
Suggests: nvidia-detect, isenkram-cli, flatpak, plasma-discover-backend-flatpak
Description: Janela de primeiros passos para o KDE Plasma, no estilo do Linux Mint
 Mostra o Boas-vindas ao iniciar: apresenta o sistema, deixa escolher a foto do
 perfil e o tema, apresenta o Discover, explica o Painel de Controle e
 procura drivers (placa de vídeo e de rede). Substitui o Boas-vindas do KDE.
 .
 Projeto escrito por IA (Claude, da Anthropic) e ainda pouco testado.
EOF
build
