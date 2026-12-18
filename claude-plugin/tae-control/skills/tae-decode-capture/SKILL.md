---
name: tae-decode-capture
description: >
  This skill should be used when the user shares a Wireshark/USBPcap or usbmon recording
  (.pcapng, .pcap) of BOSS's Tube Amp Expander editor, asks to "decode the capture",
  "read the recording", "work out the IR format", or wants to understand SysEx traffic
  between the editor and the WAZA Tube Amp Expander.
metadata:
  version: "0.1.0"
---

# Decoding a Tube Amp Expander capture

## Get the messages out

1. Use TAE Control's decoder. If the `tae-decode-capture` command isn't available, install
   TAE Control from https://github.com/anotherwildo/tae-control (`pip install` from the
   repo works) or run `python3 -m taecontrol.capture <file>` from a checkout.
2. Run `tae-decode-capture <file.pcapng>`. It writes `<name>-report.txt` (every SysEx
   message in order, and every address written with its values) and the raw messages as
   `.syx` files.
3. Read the report. Use `references/protocol.md` for the address map and message format.

## What to look for

- **Handshake:** an identity request/reply, an RQ1 of `7F 00 00 00` answered with 2, and a
  DT1 of `7F 00 00 01` = 1 (editor mode on). This confirms the recording is good.
- **IR upload (recording 07):** DT1 messages to `60 40+n 00 00`…, where `n` is the slot
  (USER 1 = `60 40`, USER 32 = `60 5F`). Within a slot: name (32 ASCII bytes) at `+00 00`,
  data from `+00 20`, data size at `+07 58`, file name at `+07 5C`.
- The editor's own code sends IR data as 32-bit words, each as 8 four-bit nibbles, at most
  119 words per message. Rebuild the full payload by concatenating messages in address
  order.

## Working out the conversion

With the payload and the original WAV:

1. Decode the words as IEEE 754 floats (big-endian nibble order). BOSS's built-in preset IRs
   in the editor decode this way to plausible impulse-response samples.
2. Load the WAV (any bit depth) as floats and compare: check sample rate (the unit runs at
   48 kHz; is the IR resampled?), length (trimmed to how many samples?), gain (normalized
   to what peak or energy?), and whether a trailer of settings follows the samples.
3. Test each hypothesis numerically (correlation, max abs error) rather than by eye, and
   report how close the match is.
4. If a second recording (07b) exists, confirm the rule holds for both before calling it solved.

Report findings in plain language first, then the exact rule TAE Control needs. Don't
claim the format is solved until a rebuilt payload matches the recorded one byte for byte.
