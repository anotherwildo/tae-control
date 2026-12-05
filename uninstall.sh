#!/usr/bin/env bash
set -euo pipefail
PREFIX="$HOME/.local"
rm -rf "$PREFIX/share/tae-control"
rm -f "$PREFIX/bin/tae-control" "$PREFIX/bin/tae-decode-capture" \
      "$PREFIX/share/applications/tae-control.desktop" \
      "$PREFIX/share/icons/hicolor/scalable/apps/tae-control.svg" \
      "$HOME/.config/autostart/tae-control.desktop"
echo "TAE Control removed. Your settings and IR library are kept in ~/.config/tae-control and ~/.local/share/tae-control/irs."
