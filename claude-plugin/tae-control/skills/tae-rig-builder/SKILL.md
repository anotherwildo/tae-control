---
name: tae-rig-builder
description: >
  This skill should be used when the user describes a tone and wants it as a Tube Amp
  Expander rig ("set up a clean Fender-style rig", "a bass DI blend", "give me settings
  for ambient delay"), asks "what does this setting do" about the WAZA Tube Amp Expander,
  or wants rig settings for the TAE Control app, the TAE Control CLAP/VST3 plugin, or an
  Ouroboros Studio TAE pedal scene.
metadata:
  version: "0.1.0"
---

# Building Tube Amp Expander rigs

The Tube Amp Expander sits after a real tube amp: it's a load box, power-amp/speaker
simulator and effects unit. It doesn't model amps. The amp gives the tone; the rig decides
the cabinet and mics (or user IRs), room, compressor, delay, reverb, EQ and output levels.

## Build a rig

1. Ask only what's needed: instrument, amp and its channel, the target sound or a
   reference, and where it's heard (speaker out on stage, line out to FOH or recording, or
   both).
2. Choose settings from `references/rig-parameters.md`. Use only values listed there, with
   their exact labels: the unit rejects anything else. Note which values are guesses to tune
   by ear.
3. Present the rig as a short table grouped like the editor (Cab & Mic, Effects, Speaker
   EQ, Line EQ, Outputs) with a one-line reason for each key choice. Leave defaults out.
4. Add how to apply it, matching what the user uses:
   - **TAE Control app:** Rig Editor → set the values → Write… to a rig slot.
   - **CLAP/VST3 plugin (Bitwig, Reaper, Ardour, Audacity…):** list the plugin parameter
     names from the `plugin` column; settings without one are set in the app.
   - **Ouroboros Studio TAE pedal scene:** give JSON in this shape, using `id` values:
     `{"rig": 2, "values": {"sim.preset_cab_type": 21, "delay.sw": 1, "delay.time": 380}}`
     where `rig` is 0–9 (rig 1 = 0) and is optional.
5. For unit-wide settings (MIDI, global EQ, USB levels) use `references/unit-setup.md`.

## Explaining settings

Explain in plain words what a setting does to the sound and when to change it, then give
its range from the reference. Useful rules of thumb:

- Line out to FOH or recording: cab/mic sim on. Speaker out to a real cab: sim isn't heard
  there, so use the speaker EQ instead.
- Dynamic mics (DYN57, DYN421) are brighter and tighter; the ribbon (RBN121) is darker
  and smoother; blending a dynamic with a ribbon is a classic guitar sound.
- For bass, keep the low end clean: a direct mix or a DI-style IR blended with the cab
  keeps lows firm while the cab adds growl.
- Delay times over 2000 are note values that follow the rig's tempo.
