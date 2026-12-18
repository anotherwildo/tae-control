#!/usr/bin/env bash
# Install TAE Control for the current user on Fedora, Debian/Ubuntu or Arch.
set -euo pipefail
cd "$(dirname "$0")"

# ./install.sh --plugin also builds and installs the CLAP/VST3 plugin (needs Rust).
WITH_PLUGIN=0
[ "${1:-}" = "--plugin" ] && WITH_PLUGIN=1

PREFIX="$HOME/.local"
APPDIR="$PREFIX/share/tae-control"
VENV="$APPDIR/venv"

# Install the system packages with whichever package manager this distro uses.
# (Anything a distro doesn't have is installed from PyPI into the app's own
# environment below instead.)
install_system_packages() {
  if command -v dnf >/dev/null; then
    sudo dnf install -y python3 python3-pip python3-pyside6 python3-numpy alsa-lib
  elif command -v apt-get >/dev/null; then
    sudo apt-get update -q
    sudo apt-get install -y python3-venv python3-pip
    for p in python3-pyside6.qtwidgets python3-numpy; do sudo apt-get install -y "$p" 2>/dev/null || true; done
  elif command -v pacman >/dev/null; then
    sudo pacman -S --needed --noconfirm python python-pip pyside6 python-numpy alsa-lib
  else
    echo "Couldn't find dnf, apt or pacman. Install Python 3 with venv and pip yourself, then run this again."
  fi
}

echo "==> Installing system packages (needs sudo)…"
install_system_packages

echo "==> Creating app environment in $VENV"
mkdir -p "$APPDIR"
python3 -m venv --system-site-packages "$VENV"
"$VENV/bin/pip" install --quiet --upgrade pip
PY_ALSA_MIDI_NO_COMPILE=1 "$VENV/bin/pip" install --quiet .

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

if [ "$WITH_PLUGIN" = 1 ]; then
  echo "==> Building the CLAP/VST3 plugin (this takes a few minutes)…"
  if ! command -v cargo >/dev/null; then
    if command -v dnf >/dev/null; then sudo dnf install -y cargo rust gcc alsa-lib-devel libX11-devel libxcb-devel mesa-libGL-devel jack-audio-connection-kit-devel
    elif command -v apt-get >/dev/null; then sudo apt-get install -y cargo gcc libasound2-dev libx11-xcb-dev libxcb1-dev libgl-dev libjack-dev
    elif command -v pacman >/dev/null; then sudo pacman -S --needed --noconfirm rust gcc alsa-lib libx11 libxcb mesa jack2
    fi
  fi
  (cd plugin && cargo build --release --locked -p tae-plugin)
  mkdir -p "$HOME/.clap" "$HOME/.vst3/TAE-Control.vst3/Contents/x86_64-linux"
  install -m755 plugin/target/release/libtae_plugin.so "$HOME/.clap/TAE-Control.clap"
  install -m755 plugin/target/release/libtae_plugin.so "$HOME/.vst3/TAE-Control.vst3/Contents/x86_64-linux/TAE-Control.so"
  install -m755 plugin/target/release/tae-control-plugin "$PREFIX/bin/tae-control-plugin"
  echo "    Installed to ~/.clap and ~/.vst3. Rescan plugins in your DAW."
fi

echo
echo "Done. Launch \"TAE Control\" from the application menu, or run: tae-control"
