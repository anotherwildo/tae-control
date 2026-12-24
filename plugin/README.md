# TAE Control plugin (CLAP / VST3)

TAE Control as a plugin for DAWs and audio apps on Linux, macOS and Windows. Put it on any track to
control the BOSS WAZA Tube Amp Expander from the DAW: switch rigs, set the cab
and mics, user IRs, compressor, delay, reverb, EQ and levels, automate any of
them, and keep them with your project. Audio passes through unchanged; the
unit makes the sound.

![TAE Control plugin](../docs/screenshot-plugin.png)

## Hosts

| Host | Format |
|---|---|
| Bitwig Studio | CLAP (or VST3) |
| Reaper, Qtractor, Carla | CLAP or VST3 |
| Ardour, Mixbus | VST3 |
| Audacity 3.2 or later | VST3 (Effect menu; best used live with Realtime effects) |

There's no LV2 build: every app above loads VST3, and nih-plug, the plugin
framework, doesn't make LV2.

## Install

- **macOS and Windows:** it comes with the TAE Control app's download (see the main README).
- **Fedora:** `sudo dnf copr enable anotherwildo/apps`, then
  `sudo dnf install tae-control-plugin`.
- **Debian 13 / Ubuntu 26.04:** add Wildo's apt repository (see
  https://github.com/anotherwildo/Packages), then `sudo apt install tae-control-plugin`.
- **Arch:** `yay -S tae-control-plugin` (AUR).

These install to `/usr/lib/clap` and `/usr/lib/vst3`.
- **From source:** `./install.sh --plugin` in the TAE Control folder builds it
  and installs to `~/.clap` and `~/.vst3`. It needs Rust (the script installs it).

Rescan plugins in your DAW afterwards. The plugin finds the unit by itself, so
there's nothing to route.

## How it behaves

- When it connects, the plugin reads the rig the unit is playing. With
  **Follow the unit** ticked, the window shows that rig's settings.
- Moving a control (or automation) sends that setting straight away to the rig
  being played. **Write…** stores it in a rig slot, asking before it replaces
  one.
- The project remembers the settings you changed in it, and sends them again
  when the project opens and the unit is connected. Settings you never touched
  are left alone.
- The full editor (every setting, unit setup, IR library) is the TAE Control
  app. Both can run at the same time on Linux and macOS; on
  Windows the unit may only work with one of them at once.
- Try it without the unit: `TAE_DEMO=1 tae-control-plugin` (or start the DAW
  with `TAE_DEMO=1`) talks to a simulated unit.

## Inside

- `tae-core/`: the editor protocol, parameter table, session and `Controller`.
  Ouroboros Studio's TAE pedal uses this crate:
  `tae-core = { git = "https://github.com/anotherwildo/tae-control" }` then
  `Controller::start_alsa("Ouroboros Studio")`, `Cmd::SelectRig`, `Cmd::Set`,
  `Cmd::Scene` and `snapshot()`.
- `tae-plugin/`: the CLAP/VST3 plugin and its window (nih-plug and egui).
- `patches/`: the same nih_plug_egui fix Ouroboros uses (no sRGB framebuffer
  request), which keeps the window from crashing some DAWs.
- `tae-core/src/params.rs` is generated from the Python app's table by
  `tools/gen_rust_params.py`, so the app and the plugin never disagree.

```bash
cargo test --release -p tae-core      # protocol, session and controller tests
cargo build --release -p tae-plugin   # target/release/libtae_plugin.so
```

`clap-validator` passes everything except four state tests that nih-plug's own
example plugins fail the same way (it tells the host about restored values a
moment later, and it can't load random bytes as a state).

## License

The plugin is GPL-3.0-or-later (nih-plug's VST3 support is GPL; see LICENSE-GPL-3.0). `tae-core` is
MIT, like the TAE Control app.
