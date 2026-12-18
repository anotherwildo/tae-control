#!/usr/bin/env bash
set -euo pipefail
PREFIX="$HOME/.local"
# Only the app's own Python environment: the IR library and saved lists in
# ~/.local/share/tae-control stay.
rm -rf "$PREFIX/share/tae-control/venv"
rm -rf "$HOME/.vst3/TAE-Control.vst3"
rm -f "$HOME/.clap/TAE-Control.clap" "$PREFIX/bin/tae-control-plugin"
rm -f "$PREFIX/bin/tae-control" "$PREFIX/bin/tae-decode-capture" \
      "$PREFIX/share/applications/tae-control.desktop" \
      "$PREFIX/share/icons/hicolor/scalable/apps/tae-control.svg" \
      "$HOME/.config/autostart/tae-control.desktop"
echo "TAE Control removed. Your settings and IR library are kept in ~/.config/tae-control and ~/.local/share/tae-control/irs."
