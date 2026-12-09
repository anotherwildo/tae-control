# Recording BOSS's editor on Windows

Since version 0.2, TAE Control edits every setting itself. What's left is
**sending IRs straight to the unit**: BOSS's editor converts each WAV into
its own format first, and we need to see that format on the wire.

**Only recording 07 is needed now.** Recordings 02 and 03 are useful extras
that double-check the settings editor. The rest are no longer needed.

This takes about 10 minutes. Nothing is changed on your Windows computer
except installing Wireshark, and the recordings contain only the USB traffic
to and from the Tube Amp Expander.

## 1. Set up (once)

1. Install BOSS's **WAZA Tube Amp Expander Driver** and **Editor** for
   Windows from the BOSS support page, if they aren't installed yet. Update
   the unit to the latest system program as BOSS describes.
2. Install **Wireshark** from wireshark.org. During setup, tick
   **Install USBPcap**. Restart Windows when it asks.
3. Plug the Tube Amp Expander in by USB and switch it on.

## 2. Find the right USB port

1. Open Wireshark. In the list of interfaces you'll see **USBPcap1**,
   **USBPcap2** and so on, one for each USB controller.
2. Click the small gear ⚙ next to each USBPcap entry. The one that lists
   **WAZA Tube Amp Expander** (or a Roland/BOSS device) is the one to use.
3. In that window, untick **Capture from all devices** and tick only the
   Tube Amp Expander. That keeps other USB devices (keyboard, mouse) out of
   the recording.

## 3. Make the recordings

Make **one recording per step**, so each file shows one thing. For each:
double-click the USBPcap interface to start, do the step, then press the red
**Stop** button and use **File → Save As…** with the name shown
(the format must be **pcapng**).

| File name | What to do while recording |
|---|---|
| `01-open-editor.pcapng` | Open the editor and wait until it has finished loading everything from the unit. Then close the editor. |
| `02-one-knob.pcapng` | Open the editor. Turn **one** setting (for example Delay **Time**) slowly from its lowest value to its highest. Note which setting you used. |
| `03-blocks.pcapng` | Turn each effect block (Compressor, Delay, Reverb, EQ, FX Loop) off and on once, in that order. |
| `04-cab-mic.pcapng` | Step through every **cabinet** type, then every **mic** type, then a couple of mic positions. |
| `05-rig-write.pcapng` | Switch to another rig, rename it to `TEST`, and press **Write** to save it. |
| `06-midi-settings.pcapng` | In **SYSTEM → MIDI SETTING**, give each block a CC number (the ones you'll use in TAE Control) and save. |
| `07-ir-load.pcapng` | Load **one** IR into **USER 32** (or any spare slot). Keep a copy of the WAV file you used. |
| `08-liveset.pcapng` | Save the LIVESET to a file on the computer, and keep that file too. |

If something goes wrong, just delete that file and record it again.

## 4. Send them over

Put all the `.pcapng` files, the IR WAV from step 7 and the LIVESET file from
step 8 in one folder, zip it, and attach the zip in our chat. Tell me which
setting you used in step 2.

## Checking a recording yourself (optional)

TAE Control can read the recordings: **File → Decode editor capture…**. Or
in a terminal:

```bash
tae-decode-capture 02-one-knob.pcapng
```

This writes `02-one-knob-report.txt`, which lists every message in order and
every address the editor wrote to, with each value it sent. It also saves the
raw messages as `.syx` files.
