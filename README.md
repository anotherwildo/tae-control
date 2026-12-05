# TAE Control

A Linux app for the **BOSS WAZA Tube Amp Expander** (the original model).
It's built with Qt for Fedora with KDE Plasma and works on any Linux desktop.

Unofficial: not made by or affiliated with BOSS or Roland.

![Control tab](docs/screenshot-control.png)

## What it does now

- **Rigs:** one-click buttons that call up rigs by program change.
- **Blocks:** turn the FX Loop, Compressor, Delay, Reverb, EQ, Solo and amp
  channel switching on or off, and tap in the delay tempo.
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

![IR Library tab](docs/screenshot-irs.png)

## Coming next

Editing every setting and sending IRs straight to the unit. BOSS doesn't
publish the editor's protocol, so it's being decoded from recordings of the
editor. [CAPTURE.md](CAPTURE.md) explains how to make them. Until then, use
BOSS's editor on Windows or macOS for those two jobs.

## Setup

1. **Install:** unzip the download and run `./install.sh`. It uses `dnf`. On
   other distros, install PySide6 and numpy, run
   `pip install --user alsa-midi`, then run `python3 -m taecontrol`.
2. **Plug in the unit by USB.** TAE Control finds it on its own.
3. **Set the unit's MIDI numbers.** The unit's MIDI control is off from the
   factory. In BOSS's editor, go to **SYSTEM → MIDI SETTING** and set:
   - a receive channel
   - a CC number for each block you want to switch
   - a PC MAP for your rigs

   Then enter the same numbers in TAE Control's **Settings** tab.

To try the interface without the unit, run `python3 -m taecontrol --demo`.

## Files

- Settings and presets are saved in `~/.config/tae-control/settings.json`.
- IRs are kept in `~/.local/share/tae-control/irs`.

## Development

```bash
pip install pytest && python3 -m pytest
```

- `taecontrol/midi.py`: the ALSA MIDI link
- `taecontrol/irlib.py`: reading, checking and writing WAV files
- `taecontrol/sysex.py`: Roland DT1/RQ1 messages
- `taecontrol/capture.py`: decodes USBPcap and usbmon recordings
- `taecontrol/gui.py`: the interface

## License

MIT
