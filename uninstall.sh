#!/bin/sh
set -e
PREFIX="${PREFIX:-/usr/local}"
rm -rf "$PREFIX/share/painel-controle"
rm -f "$PREFIX/bin/painel-de-controle" "$PREFIX/share/applications/painel-controle.desktop"
echo "Removido de $PREFIX."
