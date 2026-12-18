# Rig parameters (per rig)

Values are the numbers the unit stores. `id` is the parameter id used by the
TAE Control app; `plugin` is the CLAP/VST3 parameter (blank if not automatable).

## Cab & Mic

### Cabinet

| Setting | id | plugin | Values |
|---|---|---|---|
| Cab/mic simulation | `sim.sw` | `sim_on` | 0 = Off, 1 = On |
| Source | `sim.cab_sim_mode` | `cab_source` | 0 = BOSS cabinet; 1 = User IRs |
| BOSS cabinet | `sim.preset_cab_type` | `cab` | 0 = 4x12" Standard; 1 = 4x12" R-Fier; 2 = 4x12" Brit Stack; 3 = 4x12" Classic Stack; 21 = 4x12" Green/V30; 4 = 4x12" for FOH; 5 = 4x10" Standard; 6 = 4x10" Super Combo; 7 = 4x10" Tweed Combo; 8 = 4x10" for FOH; 9 = 2x12" Standard; 10 = 2x12" Diamond Amp; 11 = 2x12" for FOH; 12 = 1x12" Standard; 13 = 1x12" Tweed Deluxe; 14 = 1x12" Deluxe Combo; 15 = 1x12" for FOH; 16 = 1x10" Standard; 17 = 1x10" for FOH; 18 = 1x8" Standard; 19 = 1x8" Mini Combo; 20 = 1x8" for FOH |
| Room | `sim.room_type` | `room` | 0 = Manual; 1 = Anechoic; 2 = Small room; 3 = Big room; 4 = Mid room A; 5 = Mid room B |
| Direct mix | `sim.direct_mix` | `direct_mix` | 0–100 |
| Pre-mastering EQ | `sim.pre_mastering_eq_sw` |  | 0 = Off, 1 = On |
| Pre-mastering type | `sim.pre_mastering_eq_type` |  | 0 = 1; 1 = 2; 2 = 3 |

### Mic 1

| Setting | id | plugin | Values |
|---|---|---|---|
| Mic | `sim.mic1_type` | `mic1` | 0 = DYN57; 1 = DYN421; 2 = CND451; 3 = CND87; 5 = RBN121; 6 = Blend A; 7 = Blend B; 8 = Blend C; 4 = Flat |
| Distance | `sim.mic1_dst` |  | 3 = 0 cm; 4 = 1 cm; 5 = 2 cm; 6 = 3 cm; 7 = 4 cm; 8 = 5 cm; 9 = 6 cm; 10 = 7 cm; 11 = 8 cm; 12 = 9 cm; 13 = 10 cm; 14 = 11 cm; 15 = 12 cm; 16 = 13 cm; 17 = 14 cm; 18 = 15 cm; 19 = 16 cm; 20 = 17 cm; 21 = 18 cm; 22 = 19 cm; 0 = 20 cm; 1 = Medium; 2 = Long |
| Position | `sim.mic1_pos` |  | 0 = Center; 1 = 1 cm; 2 = 2 cm; 3 = 3 cm; 4 = 4 cm; 5 = 5 cm; 6 = 6 cm; 7 = 7 cm; 8 = 8 cm; 9 = 9 cm; 10 = 10 cm |
| Level | `sim.mic1_level` | `mic1_level` | 0–120 |
| Mute | `sim.mic1_mute` |  | 0 = Off, 1 = On |

### Mic 2

| Setting | id | plugin | Values |
|---|---|---|---|
| Mic | `sim.mic2_type` | `mic2` | 0 = DYN57; 1 = DYN421; 2 = CND451; 3 = CND87; 5 = RBN121; 6 = Blend A; 7 = Blend B; 8 = Blend C; 4 = Flat |
| Distance | `sim.mic2_dst` |  | 3 = 0 cm; 4 = 1 cm; 5 = 2 cm; 6 = 3 cm; 7 = 4 cm; 8 = 5 cm; 9 = 6 cm; 10 = 7 cm; 11 = 8 cm; 12 = 9 cm; 13 = 10 cm; 14 = 11 cm; 15 = 12 cm; 16 = 13 cm; 17 = 14 cm; 18 = 15 cm; 19 = 16 cm; 20 = 17 cm; 21 = 18 cm; 22 = 19 cm; 0 = 20 cm; 1 = Medium; 2 = Long |
| Position | `sim.mic2_pos` |  | 0 = Center; 1 = 1 cm; 2 = 2 cm; 3 = 3 cm; 4 = 4 cm; 5 = 5 cm; 6 = 6 cm; 7 = 7 cm; 8 = 8 cm; 9 = 9 cm; 10 = 10 cm |
| Level | `sim.mic2_level` | `mic2_level` | 0–120 |
| Mute | `sim.mic2_mute` |  | 0 = Off, 1 = On |

### User IRs

| Setting | id | plugin | Values |
|---|---|---|---|
| IR A | `sim.user_ir_a_type` | `ir_a` | 0 = User 1; 1 = User 2; 2 = User 3; 3 = User 4; 4 = User 5; 5 = User 6; 6 = User 7; 7 = User 8; 8 = User 9; 9 = User 10; 10 = User 11; 11 = User 12; 12 = User 13; 13 = User 14; 14 = User 15; 15 = User 16; 16 = User 17; 17 = User 18; 18 = User 19; 19 = User 20; 20 = User 21; 21 = User 22; 22 = User 23; 23 = User 24; 24 = User 25; 25 = User 26; 26 = User 27; 27 = User 28; 28 = User 29; 29 = User 30; 30 = User 31; 31 = User 32 |
| IR A level | `sim.user_ir_a_level` | `ir_a_level` | 0–120 |
| IR A mute | `sim.user_ir_a_mute` |  | 0 = Off, 1 = On |
| IR A phase | `sim.user_ir_a_phase` |  | 0 = Normal, 1 = Inverse |
| IR B | `sim.user_ir_b_type` | `ir_b` | 0 = User 1; 1 = User 2; 2 = User 3; 3 = User 4; 4 = User 5; 5 = User 6; 6 = User 7; 7 = User 8; 8 = User 9; 9 = User 10; 10 = User 11; 11 = User 12; 12 = User 13; 13 = User 14; 14 = User 15; 15 = User 16; 16 = User 17; 17 = User 18; 18 = User 19; 19 = User 20; 20 = User 21; 21 = User 22; 22 = User 23; 23 = User 24; 24 = User 25; 25 = User 26; 26 = User 27; 27 = User 28; 28 = User 29; 29 = User 30; 30 = User 31; 31 = User 32 |
| IR B level | `sim.user_ir_b_level` | `ir_b_level` | 0–120 |
| IR B mute | `sim.user_ir_b_mute` |  | 0 = Off, 1 = On |
| IR B phase | `sim.user_ir_b_phase` |  | 0 = Normal, 1 = Inverse |
| Time alignment | `sim.user_ir_time_alignment` |  | 0–200 |
| Mono mix | `sim.user_ir_mono_mix` |  | 0 = Off, 1 = On |

## Effects

### Compressor

| Setting | id | plugin | Values |
|---|---|---|---|
| Compressor | `comp.sw` | `comp_on` | 0 = Off, 1 = On |
| Type | `comp.type` | `comp_type` | 0 = Rack 160D; 1 = Vintage Rack U |
| Threshold | `comp.threshold` | `comp_threshold` | 0–100 |
| Ratio | `comp.ratio` |  | 0 = 1:1; 1 = 1.2:1; 2 = 1.4:1; 3 = 1.6:1; 4 = 1.8:1; 5 = 2:1; 6 = 2.3:1; 7 = 2.6:1; 8 = 3:1; 9 = 3.5:1; 10 = 4:1; 11 = 5:1; 12 = 6:1; 13 = 8:1; 14 = 10:1; 15 = 12:1; 16 = 20:1; 17 = ∞:1 |
| Level | `comp.level` | `comp_level` | 0–100 |
| Attack | `comp.attack` |  | 0–100 |
| Release | `comp.release` |  | 0–100 |

### Delay

| Setting | id | plugin | Values |
|---|---|---|---|
| Delay | `delay.sw` | `delay_on` | 0 = Off, 1 = On |
| Type | `delay.type` | `delay_type` | 0 = Single; 1 = Pan; 2 = Stereo; 3 = Analog; 4 = SDE-3000 |
| Time | `delay.time` | `delay_time` | 1–2018 (shown 1 ms to 2/1) |
| Feedback | `delay.feedback` | `delay_feedback` | 0–100 |
| High cut | `delay.high_cut` |  | 0 = 630 Hz; 1 = 800 Hz; 2 = 1 kHz; 3 = 1.25 kHz; 4 = 1.6 kHz; 5 = 2 kHz; 6 = 2.5 kHz; 7 = 3.15 kHz; 8 = 4 kHz; 9 = 5 kHz; 10 = 6.3 kHz; 11 = 8 kHz; 12 = 10 kHz; 13 = 12.5 kHz; 14 = Flat |
| Effect level | `delay.effect_level` | `delay_level` | 0–120 |
| Direct level | `delay.direct_mix` |  | 0–100 |
| Pan tap time | `delay.pan_tap_time` |  | 0–100 |
| SDE-3000 mod rate | `delay.sde3k_mod_rate` |  | 0–100 |
| SDE-3000 mod depth | `delay.sde3k_mod_depth` |  | 0–100 |
| SDE-3000 modulation | `delay.sde3k_mod_sw` |  | 0 = Off, 1 = On |
| SDE-3000 filter | `delay.sde3k_filter` |  | 0 = Off, 1 = On |
| SDE-3000 range | `delay.sde3k_range` |  | 0 = 8 kHz, 1 = 17 kHz |
| SDE-3000 delay phase | `delay.sde3k_phase` |  | 0 = Normal, 1 = Inverse |
| SDE-3000 feedback phase | `delay.sde3k_fb_phase` |  | 0 = Normal, 1 = Inverse |

### Reverb

| Setting | id | plugin | Values |
|---|---|---|---|
| Reverb | `rev.sw` | `reverb_on` | 0 = Off, 1 = On |
| Type | `rev.type` | `reverb_type` | 0 = Hall 1; 1 = Hall 2; 2 = Plate; 3 = Room 1; 4 = Room 2; 5 = Spring |
| Time | `rev.time` | `reverb_time` | 1–100 (shown 0.1 s to 10.0 s) |
| Tone | `rev.tone` | `reverb_tone` | -50–50 (shown -50 to +50) |
| Density | `rev.density` |  | 0–10 |
| Pre-delay | `rev.pre_delay` |  | 0–200 (shown 0 ms to 200 ms) |
| Low cut | `rev.low_cut` |  | 0 = Flat; 1 = 20 Hz; 2 = 25 Hz; 3 = 31.5 Hz; 4 = 40 Hz; 5 = 50 Hz; 6 = 63 Hz; 7 = 80 Hz; 8 = 100 Hz; 9 = 125 Hz; 10 = 160 Hz; 11 = 200 Hz; 12 = 250 Hz; 13 = 315 Hz; 14 = 400 Hz; 15 = 500 Hz; 16 = 630 Hz; 17 = 800 Hz |
| High cut | `rev.high_cut` |  | 0 = 630 Hz; 1 = 800 Hz; 2 = 1 kHz; 3 = 1.25 kHz; 4 = 1.6 kHz; 5 = 2 kHz; 6 = 2.5 kHz; 7 = 3.15 kHz; 8 = 4 kHz; 9 = 5 kHz; 10 = 6.3 kHz; 11 = 8 kHz; 12 = 10 kHz; 13 = 12.5 kHz; 14 = Flat |
| Low damp | `rev.low_damp` |  | -50–50 (shown -50 to +50) |
| High damp | `rev.high_damp` |  | -50–50 (shown -50 to +50) |
| Effect level | `rev.effect_level` | `reverb_level` | 0–200 |
| Send to speaker out | `rev.spout_send` |  | 0 = Off, 1 = On |
| Speaker effect level | `rev.spout_elevel` |  | 0–100 |
| Speaker direct level | `rev.spout_dlevel` |  | 0–100 |
| Send to line out | `rev.lnout_send` |  | 0 = Off, 1 = On |
| Line effect level | `rev.lnout_elevel` |  | 0–100 |
| Line direct level | `rev.lnout_dlevel` |  | 0–100 |

## Speaker EQ

### PEQ

| Setting | id | plugin | Values |
|---|---|---|---|
| EQ | `spout_eq.sw` | `spk_eq_on` | 0 = Off, 1 = On |
| Type | `spout_eq.type` |  | 0 = Parametric; 1 = Graphic |
| Speaker/line link | `spout_eq.link` |  | 0 = Off, 1 = On |
| Low cut | `spout_eq.peq_low_cut` |  | 0 = Flat; 1 = 20 Hz; 2 = 25 Hz; 3 = 31.5 Hz; 4 = 40 Hz; 5 = 50 Hz; 6 = 63 Hz; 7 = 80 Hz; 8 = 100 Hz; 9 = 125 Hz; 10 = 160 Hz; 11 = 200 Hz; 12 = 250 Hz; 13 = 315 Hz; 14 = 400 Hz; 15 = 500 Hz; 16 = 630 Hz; 17 = 800 Hz |
| Low gain | `spout_eq.peq_low_gain` |  | -20–20 (shown -20 dB to +20 dB) |
| Low-mid freq | `spout_eq.peq_lmid_freq` |  | 0 = 20 Hz; 1 = 25 Hz; 2 = 31.5 Hz; 3 = 40 Hz; 4 = 50 Hz; 5 = 63 Hz; 6 = 80 Hz; 7 = 100 Hz; 8 = 125 Hz; 9 = 160 Hz; 10 = 200 Hz; 11 = 250 Hz; 12 = 315 Hz; 13 = 400 Hz; 14 = 500 Hz; 15 = 630 Hz; 16 = 800 Hz; 17 = 1 kHz; 18 = 1.25 kHz; 19 = 1.6 kHz; 20 = 2 kHz; 21 = 2.5 kHz; 22 = 3.15 kHz; 23 = 4 kHz; 24 = 5 kHz; 25 = 6.3 kHz; 26 = 8 kHz; 27 = 10 kHz; 28 = 12.5 kHz; 29 = 16 kHz |
| Low-mid gain | `spout_eq.peq_lmid_gain` |  | -20–20 (shown -20 dB to +20 dB) |
| Low-mid Q | `spout_eq.peq_lmid_q` |  | 0 = 0.5; 1 = 1; 2 = 2; 3 = 4; 4 = 8; 5 = 16 |
| High-mid freq | `spout_eq.peq_hmid_freq` |  | 0 = 20 Hz; 1 = 25 Hz; 2 = 31.5 Hz; 3 = 40 Hz; 4 = 50 Hz; 5 = 63 Hz; 6 = 80 Hz; 7 = 100 Hz; 8 = 125 Hz; 9 = 160 Hz; 10 = 200 Hz; 11 = 250 Hz; 12 = 315 Hz; 13 = 400 Hz; 14 = 500 Hz; 15 = 630 Hz; 16 = 800 Hz; 17 = 1 kHz; 18 = 1.25 kHz; 19 = 1.6 kHz; 20 = 2 kHz; 21 = 2.5 kHz; 22 = 3.15 kHz; 23 = 4 kHz; 24 = 5 kHz; 25 = 6.3 kHz; 26 = 8 kHz; 27 = 10 kHz; 28 = 12.5 kHz; 29 = 16 kHz |
| High-mid gain | `spout_eq.peq_hmid_gain` |  | -20–20 (shown -20 dB to +20 dB) |
| High-mid Q | `spout_eq.peq_hmid_q` |  | 0 = 0.5; 1 = 1; 2 = 2; 3 = 4; 4 = 8; 5 = 16 |
| High cut | `spout_eq.peq_high_cut` |  | 0 = 630 Hz; 1 = 800 Hz; 2 = 1 kHz; 3 = 1.25 kHz; 4 = 1.6 kHz; 5 = 2 kHz; 6 = 2.5 kHz; 7 = 3.15 kHz; 8 = 4 kHz; 9 = 5 kHz; 10 = 6.3 kHz; 11 = 8 kHz; 12 = 10 kHz; 13 = 12.5 kHz; 14 = 16 kHz; 15 = Flat |
| High gain | `spout_eq.peq_high_gain` |  | -20–20 (shown -20 dB to +20 dB) |
| Level | `spout_eq.peq_level` |  | -20–20 (shown -20 dB to +20 dB) |

### Graphic EQ

| Setting | id | plugin | Values |
|---|---|---|---|
| 31 Hz | `spout_eq.geq_31hz_gain` |  | -20–20 (shown -20 dB to +20 dB) |
| 63 Hz | `spout_eq.geq_63hz_gain` |  | -20–20 (shown -20 dB to +20 dB) |
| 125 Hz | `spout_eq.geq_125hz_gain` |  | -20–20 (shown -20 dB to +20 dB) |
| 250 Hz | `spout_eq.geq_250hz_gain` |  | -20–20 (shown -20 dB to +20 dB) |
| 500 Hz | `spout_eq.geq_500hz_gain` |  | -20–20 (shown -20 dB to +20 dB) |
| 1 kHz | `spout_eq.geq_1khz_gain` |  | -20–20 (shown -20 dB to +20 dB) |
| 2 kHz | `spout_eq.geq_2khz_gain` |  | -20–20 (shown -20 dB to +20 dB) |
| 4 kHz | `spout_eq.geq_4khz_gain` |  | -20–20 (shown -20 dB to +20 dB) |
| 8 kHz | `spout_eq.geq_8khz_gain` |  | -20–20 (shown -20 dB to +20 dB) |
| 16 kHz | `spout_eq.geq_16khz_gain` |  | -20–20 (shown -20 dB to +20 dB) |
| Level | `spout_eq.geq_level` |  | -20–20 (shown -20 dB to +20 dB) |

## Line EQ

### PEQ

| Setting | id | plugin | Values |
|---|---|---|---|
| EQ | `lnout_eq.sw` | `line_eq_on` | 0 = Off, 1 = On |
| Type | `lnout_eq.type` |  | 0 = Parametric; 1 = Graphic |
| Speaker/line link | `lnout_eq.link` |  | 0 = Off, 1 = On |
| Low cut | `lnout_eq.peq_low_cut` |  | 0 = Flat; 1 = 20 Hz; 2 = 25 Hz; 3 = 31.5 Hz; 4 = 40 Hz; 5 = 50 Hz; 6 = 63 Hz; 7 = 80 Hz; 8 = 100 Hz; 9 = 125 Hz; 10 = 160 Hz; 11 = 200 Hz; 12 = 250 Hz; 13 = 315 Hz; 14 = 400 Hz; 15 = 500 Hz; 16 = 630 Hz; 17 = 800 Hz |
| Low gain | `lnout_eq.peq_low_gain` |  | -20–20 (shown -20 dB to +20 dB) |
| Low-mid freq | `lnout_eq.peq_lmid_freq` |  | 0 = 20 Hz; 1 = 25 Hz; 2 = 31.5 Hz; 3 = 40 Hz; 4 = 50 Hz; 5 = 63 Hz; 6 = 80 Hz; 7 = 100 Hz; 8 = 125 Hz; 9 = 160 Hz; 10 = 200 Hz; 11 = 250 Hz; 12 = 315 Hz; 13 = 400 Hz; 14 = 500 Hz; 15 = 630 Hz; 16 = 800 Hz; 17 = 1 kHz; 18 = 1.25 kHz; 19 = 1.6 kHz; 20 = 2 kHz; 21 = 2.5 kHz; 22 = 3.15 kHz; 23 = 4 kHz; 24 = 5 kHz; 25 = 6.3 kHz; 26 = 8 kHz; 27 = 10 kHz; 28 = 12.5 kHz; 29 = 16 kHz |
| Low-mid gain | `lnout_eq.peq_lmid_gain` |  | -20–20 (shown -20 dB to +20 dB) |
| Low-mid Q | `lnout_eq.peq_lmid_q` |  | 0 = 0.5; 1 = 1; 2 = 2; 3 = 4; 4 = 8; 5 = 16 |
| High-mid freq | `lnout_eq.peq_hmid_freq` |  | 0 = 20 Hz; 1 = 25 Hz; 2 = 31.5 Hz; 3 = 40 Hz; 4 = 50 Hz; 5 = 63 Hz; 6 = 80 Hz; 7 = 100 Hz; 8 = 125 Hz; 9 = 160 Hz; 10 = 200 Hz; 11 = 250 Hz; 12 = 315 Hz; 13 = 400 Hz; 14 = 500 Hz; 15 = 630 Hz; 16 = 800 Hz; 17 = 1 kHz; 18 = 1.25 kHz; 19 = 1.6 kHz; 20 = 2 kHz; 21 = 2.5 kHz; 22 = 3.15 kHz; 23 = 4 kHz; 24 = 5 kHz; 25 = 6.3 kHz; 26 = 8 kHz; 27 = 10 kHz; 28 = 12.5 kHz; 29 = 16 kHz |
| High-mid gain | `lnout_eq.peq_hmid_gain` |  | -20–20 (shown -20 dB to +20 dB) |
| High-mid Q | `lnout_eq.peq_hmid_q` |  | 0 = 0.5; 1 = 1; 2 = 2; 3 = 4; 4 = 8; 5 = 16 |
| High cut | `lnout_eq.peq_high_cut` |  | 0 = 630 Hz; 1 = 800 Hz; 2 = 1 kHz; 3 = 1.25 kHz; 4 = 1.6 kHz; 5 = 2 kHz; 6 = 2.5 kHz; 7 = 3.15 kHz; 8 = 4 kHz; 9 = 5 kHz; 10 = 6.3 kHz; 11 = 8 kHz; 12 = 10 kHz; 13 = 12.5 kHz; 14 = 16 kHz; 15 = Flat |
| High gain | `lnout_eq.peq_high_gain` |  | -20–20 (shown -20 dB to +20 dB) |
| Level | `lnout_eq.peq_level` |  | -20–20 (shown -20 dB to +20 dB) |

### Graphic EQ

| Setting | id | plugin | Values |
|---|---|---|---|
| 31 Hz | `lnout_eq.geq_31hz_gain` |  | -20–20 (shown -20 dB to +20 dB) |
| 63 Hz | `lnout_eq.geq_63hz_gain` |  | -20–20 (shown -20 dB to +20 dB) |
| 125 Hz | `lnout_eq.geq_125hz_gain` |  | -20–20 (shown -20 dB to +20 dB) |
| 250 Hz | `lnout_eq.geq_250hz_gain` |  | -20–20 (shown -20 dB to +20 dB) |
| 500 Hz | `lnout_eq.geq_500hz_gain` |  | -20–20 (shown -20 dB to +20 dB) |
| 1 kHz | `lnout_eq.geq_1khz_gain` |  | -20–20 (shown -20 dB to +20 dB) |
| 2 kHz | `lnout_eq.geq_2khz_gain` |  | -20–20 (shown -20 dB to +20 dB) |
| 4 kHz | `lnout_eq.geq_4khz_gain` |  | -20–20 (shown -20 dB to +20 dB) |
| 8 kHz | `lnout_eq.geq_8khz_gain` |  | -20–20 (shown -20 dB to +20 dB) |
| 16 kHz | `lnout_eq.geq_16khz_gain` |  | -20–20 (shown -20 dB to +20 dB) |
| Level | `lnout_eq.geq_level` |  | -20–20 (shown -20 dB to +20 dB) |

## Outputs

### Levels

| Setting | id | plugin | Values |
|---|---|---|---|
| Speaker out level | `spout.level` | `spk_level` | 0–120 |
| Speaker level link | `spout.level_link` |  | 0 = Off, 1 = On |
| Line out level | `lnout.level` | `line_level` | 0–120 |
| Line level link | `lnout.level_link` |  | 0 = Off, 1 = On |

### Rig

| Setting | id | plugin | Values |
|---|---|---|---|
| FX loop | `pref.fx_loop` | `fx_loop` | 0 = Off, 1 = On |
| Amp control | `pref.amp_ctl` | `amp_ctl` | 0 = Off, 1 = On |
| Tempo (BPM) | `tempo.bpm` | `tempo` | 40–250 |
| Transient suppressor | `tr_suppress.sw` | `tr_suppress` | 0 = Off, 1 = On |
| High reduction | `tr_suppress.high_reduction` |  | 0–200 |


Delay time: 1–2000 = milliseconds; 2001–2018 = note values 1/32, 1/16T, 1/32D, 1/16, 1/8T, 1/16D, 1/8, 1/4T, 1/8D, 1/4, 1/2T, 1/4D, 1/2, 1/1T, 1/2D, 1/1, 1/1D, 2/1.
