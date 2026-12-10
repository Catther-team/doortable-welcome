#!/bin/sh
# Instala em $PREFIX (padrão: /usr/local). Uso: sudo ./install.sh   |   PREFIX=$HOME/.local ./install.sh
set -e
PREFIX="${PREFIX:-/usr/local}"
DIR="$(cd "$(dirname "$0")" && pwd)"
LIB="$PREFIX/share/painel-controle"

install -d "$LIB" "$PREFIX/bin" "$PREFIX/share/applications"
rm -rf "$LIB/painel_controle"
cp -r "$DIR/painel_controle" "$LIB/"
find "$LIB" -name '__pycache__' -type d -prune -exec rm -rf {} +

cat > "$PREFIX/bin/painel-de-controle" <<LAUNCH
#!/bin/sh
PYTHONPATH="$LIB\${PYTHONPATH:+:\$PYTHONPATH}" exec python3 -m painel_controle "\$@"
LAUNCH
chmod 755 "$PREFIX/bin/painel-de-controle"
install -m 644 "$DIR/data/painel-controle.desktop" "$PREFIX/share/applications/painel-controle.desktop"

echo "Instalado em $PREFIX. Rode: painel-de-controle"
