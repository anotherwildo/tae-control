#!/usr/bin/env bash
# Install TAE Control for the current user on Fedora (KDE Plasma or any desktop).
set -euo pipefail
cd "$(dirname "$0")"

PREFIX="$HOME/.local"
APPDIR="$PREFIX/share/tae-control"
VENV="$APPDIR/venv"

echo "==> Installing system packages (needs sudo)…"
sudo dnf install -y python3 python3-pip python3-pyside6 python3-numpy alsa-lib

echo "==> Creating app environment in $VENV"
mkdir -p "$APPDIR"
python3 -m venv --system-site-packages "$VENV"
"$VENV/bin/pip" install --quiet --upgrade pip
"$VENV/bin/pip" install --quiet .

echo "==> Adding launcher, menu entry and icon"
mkdir -p "$PREFIX/bin" "$PREFIX/share/applications" "$PREFIX/share/icons/hicolor/scalable/apps"
ln -sf "$VENV/bin/tae-control" "$PREFIX/bin/tae-control"
ln -sf "$VENV/bin/tae-decode-capture" "$PREFIX/bin/tae-decode-capture"
install -m644 data/tae-control.desktop "$PREFIX/share/applications/tae-control.desktop"
sed -i "s|^Exec=tae-control|Exec=$PREFIX/bin/tae-control|" "$PREFIX/share/applications/tae-control.desktop"
install -m644 taecontrol/icons/tae-control.svg "$PREFIX/share/icons/hicolor/scalable/apps/tae-control.svg"
update-desktop-database "$PREFIX/share/applications" 2>/dev/null || true
kbuildsycoca6 >/dev/null 2>&1 || true

# Make sure the ALSA sequencer is available now and after reboot.
if [ ! -e /dev/snd/seq ]; then
  echo "==> Loading snd-seq kernel module"
  sudo modprobe snd-seq || true
  echo snd-seq | sudo tee /etc/modules-load.d/snd-seq.conf >/dev/null
fi

echo
echo "Done. Launch \"TAE Control\" from the application menu, or run: tae-control"
