---
name: tae-capture-ir
description: >
  This skill should be used when the user wants to "record BOSS's editor loading an IR",
  "make recording 07", "capture the IR upload", "do the Wireshark capture", or asks how to
  record USB traffic between the WAZA Tube Amp Expander editor and the unit on Windows
  so TAE Control can learn to send IRs.
metadata:
  version: "0.1.0"
---

# Recording BOSS's editor loading an IR

TAE Control can edit every setting on the Tube Amp Expander but can't yet send IRs.
BOSS's Windows editor converts a WAV into its own format before sending it, and the
conversion lives inside the editor program. One USB recording of the editor loading one
known WAV is enough to work it out: the recording shows what went over the cable, and
the WAV shows what went in.

## Guide the user

Walk through these steps one at a time, waiting for the user to finish each before the
next when they're doing it live. Keep the language plain.

1. **Pick one IR and keep a copy.** A short cab IR, ideally mono, 48 kHz, 24-bit (one
   from God's Cab is fine). The exact same file must be sent with the recording.
2. **Install BOSS's software on Windows.** The WAZA Tube Amp Expander driver first, then
   Editor 3.0.0. The unit needs system program 3.00 or later.
3. **Install Wireshark with USBPcap** from wireshark.org: tick "Install USBPcap" in the
   installer, then restart Windows when asked.
4. **Connect and open the editor.** Plug the unit in by USB, switch it on, open the editor
   and wait until it has finished loading. Leave it open.
5. **Choose the right USB port in Wireshark.** Click the gear next to each USBPcap entry
   until one lists the Tube Amp Expander (or a Roland/BOSS device). Untick "Capture from
   all devices" and tick only the unit.
6. **Record the IR load.** Start capturing on that USBPcap entry, then in the editor load
   the WAV into USER 32 or any slot the user doesn't mind losing (it overwrites the slot).
   Wait until the editor says it has finished and the new name shows.
7. **Stop and save** as `07-ir-load` in pcapng format.
8. **Send it.** Zip `07-ir-load.pcapng` with the WAV and say which slot and name were used.

Optional, and very helpful: repeat steps 6–7 with a second, different IR into another spare
slot, saved as `07b-ir-load`. Two input/output pairs make the conversion much easier to
pin down.

## Things to watch for

- If anything else is changed in the editor during the recording, delete it and record
  again: one recording should show one thing.
- If no USBPcap entry lists the unit, the driver isn't installed or Windows wasn't
  restarted after installing USBPcap.
- Before sending, the user can check the recording on Linux in TAE Control with
  File → Decode editor capture…: it should list many messages to addresses starting `60`
  (the IR slots). Use the tae-decode-capture skill to read the result.

See `references/troubleshooting.md` for less common problems.
