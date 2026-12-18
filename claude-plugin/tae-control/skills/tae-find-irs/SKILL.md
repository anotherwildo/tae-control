---
name: tae-find-irs
description: >
  This skill should be used when the user asks for "free IRs", "cab IRs for bass",
  "impulse responses for my Tube Amp Expander", "which IR pack should I get", or wants
  help choosing, importing or slot-planning guitar or bass cabinet IRs for the
  WAZA Tube Amp Expander or TAE Control.
metadata:
  version: "0.1.0"
---

# Finding free IRs for the Tube Amp Expander

## Recommend packs

1. Ask (or infer) the instrument (guitar or bass), the sound or genre, and whether the user
   wants one go-to cab or a range to explore.
2. Start from `references/free-packs.md`, TAE Control's own list. Each entry links to the
   maker's own page; never suggest re-hosted copies. For anything newer or more specific,
   search the web, and prefer the maker's own site.
3. Suggest two to four packs with one line each on why they fit. Mention any sign-up the
   download needs.
4. For a wider search, point to TONE3000 (tone3000.com), which TAE Control can search
   directly from its Get IRs tab once a free TONE3000 app key is added.

## What the unit accepts

WAV, 44.1, 48 or 96 kHz, 16-bit, 24-bit or 32-bit float, up to 500 ms. Mono is simplest.
TAE Control's IR Library checks each file against this and can make trimmed, normalized
copies. The unit has 32 USER slots, and each rig can use two of them (IR A and IR B), mixed
with time alignment.

## Getting them onto the unit

1. Download the pack's zip from the maker's page.
2. In TAE Control, open **Get IRs**, select the pack, and press **Import downloaded pack…**
   (or drag WAVs into the IR Library).
3. In **IR Library**, check the files, give each one a USER slot, and export the numbered
   folder.
4. Load that folder with BOSS's editor. TAE Control can't send IRs straight to the unit yet
   (see the tae-capture-ir skill for how to help with that).
5. In the Rig Editor, set **Source** to User IRs and choose IR A/B for each rig.

## Licences

Free IRs usually allow use in your own music but not re-sharing the files. Say so when the
user talks about sharing packs, and check the pack's own terms when unsure.
