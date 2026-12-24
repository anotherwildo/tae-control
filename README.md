# Ouroboros TAE Control

An app for the **BOSS WAZA Tube Amp Expander** (the original model), for Linux,
macOS and Windows. It's built with Qt.

Unofficial: not made by or affiliated with BOSS or Roland.

![Rig Editor](docs/screenshot-editor.png)

## What it does

- **Rig Editor:** edit every setting of all 10 rigs, the same way BOSS's
  editor does: cab and mic simulation (22 BOSS cabinets, two mics, user IR
  A/B, room, time alignment), compressor, delay, reverb, speaker-out and
  line-out EQ (parametric or graphic), output levels, FX loop, amp control
  and tempo. Changes play straight away; **Write** stores them in a rig
  slot (with a confirmation before anything is replaced).
- **Unit Setup:** the unit's own settings: MIDI channels and the CC numbers
  it listens to, global EQ, USB audio levels, foot volume, speaker polarity
  and the program-change map. One button copies TAE Control's CC numbers to
  the unit, so you no longer need Windows to set up MIDI.
- **Get IRs:** find free cabinet IRs for guitar and bass.
  - A list of free packs from their makers (God's Cab, Kalthallen, Origin
    Effects, Shift Line bass and more). Open the download page, then import
    the .zip in one step. The list updates from GitHub.
  - Search the [TONE3000](https://www.tone3000.com) community library and
    download IR sets straight into your IR Library (needs a free TONE3000
    account and app key; see below).
- **Rigs:** one-click buttons that call up rigs by program change.
- **Blocks:** turn the FX Loop, Compressor, Delay, Reverb, EQs and amp
  control on or off by CC, and tap in the delay tempo.
- **Presets:** save a rig plus block states and a delay tempo under a name,
  such as a song or a venue, and recall it with one click.
- **IR library:**
  - keeps your speaker IRs in one place
  - checks each one against what the unit accepts (WAV, 44.1/48/96 kHz,
    16/24-bit or 32-bit float, up to 500 ms)
  - draws its frequency response
  - makes trimmed, normalised copies
- **Slot plan:** plan what goes in USER 1–32 and export a numbered folder.
- **MIDI Monitor:** shows everything the unit sends, sends your own SysEx,
  and decodes USB recordings of BOSS's editor.
- Dark, light or follow-system theme.

![Get IRs tab](docs/screenshot-getirs.png)

*The TONE3000 results in this screenshot are demo data.*

## Plugins

### CLAP / VST3 plugin

Control the unit from Bitwig, Reaper, Ardour, Audacity or Carla: rig, cab and
mics, user IRs, compressor, delay, reverb, EQ and levels as parameters you can
automate and save with the project. See [plugin/README.md](plugin/README.md).
Install with `sudo dnf install tae-control-plugin` (Fedora Copr),
`sudo apt install tae-control-plugin` (Wildo's apt repo), `yay -S tae-control-plugin`
(AUR), or `./install.sh --plugin`.

![Plugin](docs/screenshot-plugin.png)

### Claude plugin

`claude-plugin/tae-control` adds four skills to Claude: a step-by-step guide to
recording BOSS's editor loading an IR, decoding those recordings, finding free
guitar and bass IRs, and turning a tone description into rig settings for the
app, the plugin or an Ouroboros Studio scene. Zip the folder's contents as
`tae-control.plugin` to install it.

## Not done yet: sending IRs to the unit

BOSS's editor converts each WAV into its own format before sending it, and
that conversion happens inside the Windows program. TAE Control knows where
the 32 IR slots are and how the data is sent, but not yet how the WAV is
converted. One recording of BOSS's editor loading an IR (step 07 in
[CAPTURE.md](CAPTURE.md)) should be enough to work it out. Until then, plan
your slots in the IR Library tab, export the numbered folder, and load it
with BOSS's editor.

## Status

The editor protocol was worked out from BOSS's own editor software. Version
0.2 and later have been tested against a simulated unit, not yet the real one. When
you first connect, look at a few settings to check they match the unit
before writing any rigs.

## Install on macOS or Windows

Download it from the [latest release](https://github.com/anotherwildo/tae-control/releases)
that has a Mac or Windows file:

- **Mac:** `Ouroboros-TAE-Control-…-macOS-Apple-Silicon.dmg` (M1 or later) or
  `Ouroboros-TAE-Control-…-macOS-Intel.dmg`. Open it and drag Ouroboros TAE Control to Applications. The
  **Plugins** folder has the CLAP and VST3 plugins, and `Read me.txt` says where they go.
- **Windows 10 or 11:** run `Ouroboros-TAE-Control-…-Windows-Setup.exe`. It installs the app and,
  if you leave them ticked, the CLAP and VST3 plugins.

Until the downloads are signed, your system warns you the first time:

- **Mac:** open TAE Control once, then go to **System Settings > Privacy & Security** and
  click **Open Anyway**.
- **Windows:** click **More info**, then **Run anyway**.

If the unit doesn't show up, install BOSS's USB driver for it from BOSS's support site.

**On Windows, one program at a time:** the unit may only work with one MIDI program at
once. If TAE Control says the unit can't be opened, close BOSS's editor, your DAW or the
TAE Control plugin first.

## Setup

1. **Install:** on macOS or Windows, see above. On Linux, unzip the download and run `./install.sh`. It uses dnf, apt or pacman. On
   other distros, install PySide6 and numpy, run
   `pip install --user alsa-midi`, then run `python3 -m taecontrol`.
2. **Plug in the unit by USB.** TAE Control finds it on its own.
3. **Connect the editor:** open **Rig Editor** and press **Connect to the
   unit**. This needs system program 3.00 or later on the unit.
4. **Set up MIDI switching (optional):** the unit's MIDI control is off from
   the factory. Enter the CC numbers you want in **Settings**, then press
   **Send TAE Control's CC numbers to the unit** in **Unit Setup**.

### TONE3000 search (optional)

TONE3000 only lets registered apps use its library, so each user adds their own free key:

1. Make a free account at [tone3000.com](https://www.tone3000.com).
2. At [tone3000.com/api](https://www.tone3000.com/api), create an app key.
3. In **Get IRs**, paste the **publishable** key (never the secret
   `t3k_cs_…` one), press **Save key**, then **Sign in to TONE3000**.

Each IR set shows its licence. TONE3000's own licence lets you use the files
freely but not re-share them.

To try the interface without the unit, run `python3 -m taecontrol --demo`.

## Files

- Settings and presets are saved in `~/.config/tae-control/settings.json`.
- IRs are kept in `~/.local/share/tae-control/irs`.
- Your TONE3000 sign-in is kept in `~/.config/tae-control/tone3000.json`
  (readable only by you).
- On a Mac all of these are in `~/Library/Application Support/tae-control`, and on
  Windows in `%APPDATA%\tae-control`.

## Development

```bash
pip install pytest && python3 -m pytest
```

- `taecontrol/midi.py`: the ALSA MIDI link (Linux)
- `taecontrol/midi_portable.py`: the RtMidi link (macOS and Windows)
- `taecontrol/irlib.py`: reading, checking and writing WAV files
- `taecontrol/sysex.py`: Roland DT1/RQ1 messages
- `taecontrol/protocol.py`: the unit's address map, value encoding and commands
- `taecontrol/tae_params.py`: parameter table (made by `tools/gen_params.py`)
- `taecontrol/device.py`: editor session, plus a simulated unit for demo mode and tests
- `taecontrol/editor_spec.py`, `editor_gui.py`: Rig Editor and Unit Setup pages
- `taecontrol/irsources.py`, `irs_gui.py`: free-pack list, pack import, TONE3000 client
- `catalog/ir-packs.json`: the free-pack list the app downloads. To suggest
  a pack, open a pull request; link only to the maker's own page.
- `taecontrol/capture.py`: decodes USBPcap and usbmon recordings
- `taecontrol/gui.py`: the interface

## License

MIT

## Install on Debian, Ubuntu or Arch

**Debian 13 and Ubuntu 26.04:** add the apt repository once, then install as usual. Updates come with `sudo apt upgrade`.

```bash
sudo curl -fsSLo /etc/apt/keyrings/wildo-apps.gpg https://anotherwildo.github.io/Packages/wildo-apps.gpg
sudo curl -fsSLo /etc/apt/sources.list.d/wildo-apps.sources https://anotherwildo.github.io/Packages/wildo-apps.sources
sudo apt update
sudo apt install tae-control
```

**Arch Linux:** from the AUR, for example `yay -S tae-control`.

These packages are built from this repository's release tags by
[anotherwildo/packages](https://github.com/anotherwildo/Packages).

## Install from Copr (Fedora)

```bash
sudo dnf copr enable anotherwildo/apps
sudo dnf install tae-control
```

New versions then arrive with your normal `sudo dnf upgrade` (or in Discover). If you
installed TAE Control earlier with `install.sh`, run `./uninstall.sh` first so the old copy
doesn't shadow the packaged one.

## Publishing a release

1. Bump `version` in `pyproject.toml` and add an entry to `%changelog` in
   `packaging/tae-control.spec`.
2. Commit, then tag and push: `git tag vX.Y.Z && git push origin main vX.Y.Z`.
3. Publish a release for the tag on GitHub. The **macOS and Windows** workflow builds the
   Mac disk images and the Windows installer and attaches them.

The **Copr release** workflow checks the tag matches `pyproject.toml` and starts a build in
the `anotherwildo/apps` Copr project. The **RPM build** workflow test-builds and installs
the package on every push. It needs the repository secret `COPR_CONFIG` (your token from
<https://copr.fedorainfracloud.org/api/>) and the repository variable `COPR_PROJECT` set to
`anotherwildo/apps`.
