# Tube Amp Expander editor protocol (as used by TAE Control)

## Messages (Roland format)

- DT1 (data set): `F0 41 <dev> 00 00 00 59 12 <addr×4> <data…> <sum> F7`
- RQ1 (data request): `F0 41 <dev> 00 00 00 59 11 <addr×4> <size×4> <sum> F7`
- Device ID is usually `10`. Model ID `00 00 00 59`.
- Addresses and sizes are four 7-bit bytes. Checksum: `(128 − sum(addr+data) % 128) % 128`.
- Identity request `F0 7E 7F 06 01 F7`; reply starts `F0 7E <dev> 06 02 41 59 …`.

## Commands

| Address | Meaning |
|---|---|
| `7F 00 00 00` | Communication level (read; must be 2) |
| `7F 00 00 01` | Editor mode: 1 on, 0 off |
| `7F 00 00 10` | Version text (8 bytes, e.g. `3.00 040`) |
| `7F 00 01 00` | Select rig: data `00 <rig 0-9>` |
| `7F 00 01 04` | Write rig: data `00 <rig 0-9>`; the unit echoes it |

## Memory map

| Address | Contents |
|---|---|
| `00 00 00 00` | System settings |
| `10 00 00 00` | Rig being played (edit buffer) |
| `10 01 00 00` … `10 0A 00 00` | Stored rigs 1–10 |
| `60 40 00 00` + `n × 01 00 00` | User IR slot n (0–31) |

Within an IR slot: `+00 00` name (32 chars), `+00 20` data (32-bit words), `+07 58` data
size, `+07 5C` file name.

## Values

Numbers are stored as one 7-bit byte or split over 2, 4 or 8 four-bit nibbles (most
significant first). Some have an offset: stored = shown + offset (for example EQ gains
−20…+20 are stored 0…40). The full parameter list is in TAE Control's
`taecontrol/tae_params.py`.
