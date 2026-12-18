# Unit settings (whole unit)

Values are the numbers the unit stores. `id` is the parameter id used by the
TAE Control app; `plugin` is the CLAP/VST3 parameter (blank if not automatable).

## MIDI

### Channels

| Setting | id | plugin | Values |
|---|---|---|---|
| Receive channel | `midi.rx_ch` |  | 0 = Off; 1 = Ch 1; 2 = Ch 2; 3 = Ch 3; 4 = Ch 4; 5 = Ch 5; 6 = Ch 6; 7 = Ch 7; 8 = Ch 8; 9 = Ch 9; 10 = Ch 10; 11 = Ch 11; 12 = Ch 12; 13 = Ch 13; 14 = Ch 14; 15 = Ch 15; 16 = Ch 16 |
| Omni (all channels) | `midi.rx_omni` |  | 0 = Off, 1 = On |
| Send channel | `midi.tx_ch` |  | 0 = Off; 1 = Ch 1; 2 = Ch 2; 3 = Ch 3; 4 = Ch 4; 5 = Ch 5; 6 = Ch 6; 7 = Ch 7; 8 = Ch 8; 9 = Ch 9; 10 = Ch 10; 11 = Ch 11; 12 = Ch 12; 13 = Ch 13; 14 = Ch 14; 15 = Ch 15; 16 = Ch 16; 17 = Same as receive |
| MIDI IN thru | `midi.midi_in_thru` |  | 0 = Off; 1 = MIDI OUT; 2 = USB OUT; 3 = USB/MIDI |
| USB IN thru | `midi.usb_in_thru` |  | 0 = Off; 1 = MIDI OUT; 2 = USB OUT; 3 = USB/MIDI |
| Sync clock | `midi.sync_clock` |  | 0 = Auto; 1 = Internal; 2 = USB (auto); 3 = MIDI (auto) |
| Clock out | `midi.clock_out` |  | 0 = Off, 1 = On |

### Control change numbers the unit listens to

| Setting | id | plugin | Values |
|---|---|---|---|
| FX loop | `midi.rx_cc_fx_loop` |  | 0 = Off … 95 = CC#95 |
| Amp control | `midi.rx_cc_amp_ctl` |  | 0 = Off … 95 = CC#95 |
| Compressor | `midi.rx_cc_comp` |  | 0 = Off … 95 = CC#95 |
| Delay | `midi.rx_cc_delay` |  | 0 = Off … 95 = CC#95 |
| Reverb | `midi.rx_cc_reverb` |  | 0 = Off … 95 = CC#95 |
| Speaker out solo/EQ | `midi.rx_cc_spout_eq` |  | 0 = Off … 95 = CC#95 |
| Line out EQ | `midi.rx_cc_lnout_eq` |  | 0 = Off … 95 = CC#95 |
| Sends: pre-FX foot volume | `midi.tx_cc_fv_prefx` |  | 0 = Off … 95 = CC#95 |
| Sends: main foot volume | `midi.tx_cc_fv_main` |  | 0 = Off … 95 = CC#95 |

## Global EQ

### Speaker out

| Setting | id | plugin | Values |
|---|---|---|---|
| Global EQ | `spout_eq.sw` | `spk_eq_on` | 0 = Off, 1 = On |
| Link to line out | `spout_eq.link` |  | 0 = Off, 1 = On |
| Low cut | `spout_eq.low_cut` |  | 0 = Flat; 1 = 20 Hz; 2 = 25 Hz; 3 = 31.5 Hz; 4 = 40 Hz; 5 = 50 Hz; 6 = 63 Hz; 7 = 80 Hz; 8 = 100 Hz; 9 = 125 Hz; 10 = 160 Hz; 11 = 200 Hz; 12 = 250 Hz; 13 = 315 Hz; 14 = 400 Hz; 15 = 500 Hz; 16 = 630 Hz; 17 = 800 Hz |
| Low gain | `spout_eq.low_gain` |  | -20–20 (shown -20 dB to +20 dB) |
| Mid freq | `spout_eq.mid_freq` |  | 0 = 20 Hz; 1 = 25 Hz; 2 = 31.5 Hz; 3 = 40 Hz; 4 = 50 Hz; 5 = 63 Hz; 6 = 80 Hz; 7 = 100 Hz; 8 = 125 Hz; 9 = 160 Hz; 10 = 200 Hz; 11 = 250 Hz; 12 = 315 Hz; 13 = 400 Hz; 14 = 500 Hz; 15 = 630 Hz; 16 = 800 Hz; 17 = 1 kHz; 18 = 1.25 kHz; 19 = 1.6 kHz; 20 = 2 kHz; 21 = 2.5 kHz; 22 = 3.15 kHz; 23 = 4 kHz; 24 = 5 kHz; 25 = 6.3 kHz; 26 = 8 kHz; 27 = 10 kHz; 28 = 12.5 kHz; 29 = 16 kHz |
| Mid gain | `spout_eq.mid_gain` |  | -20–20 (shown -20 dB to +20 dB) |
| Mid Q | `spout_eq.mid_q` |  | 0 = 0.5; 1 = 1; 2 = 2; 3 = 4; 4 = 8; 5 = 16 |
| High cut | `spout_eq.high_cut` |  | 0 = 630 Hz; 1 = 800 Hz; 2 = 1 kHz; 3 = 1.25 kHz; 4 = 1.6 kHz; 5 = 2 kHz; 6 = 2.5 kHz; 7 = 3.15 kHz; 8 = 4 kHz; 9 = 5 kHz; 10 = 6.3 kHz; 11 = 8 kHz; 12 = 10 kHz; 13 = 12.5 kHz; 14 = 16 kHz; 15 = Flat |
| High gain | `spout_eq.high_gain` |  | -20–20 (shown -20 dB to +20 dB) |

### Line out

| Setting | id | plugin | Values |
|---|---|---|---|
| Global EQ | `lnout_eq.sw` | `line_eq_on` | 0 = Off, 1 = On |
| Low cut | `lnout_eq.low_cut` |  | 0 = Flat; 1 = 20 Hz; 2 = 25 Hz; 3 = 31.5 Hz; 4 = 40 Hz; 5 = 50 Hz; 6 = 63 Hz; 7 = 80 Hz; 8 = 100 Hz; 9 = 125 Hz; 10 = 160 Hz; 11 = 200 Hz; 12 = 250 Hz; 13 = 315 Hz; 14 = 400 Hz; 15 = 500 Hz; 16 = 630 Hz; 17 = 800 Hz |
| Low gain | `lnout_eq.low_gain` |  | -20–20 (shown -20 dB to +20 dB) |
| Mid freq | `lnout_eq.mid_freq` |  | 0 = 20 Hz; 1 = 25 Hz; 2 = 31.5 Hz; 3 = 40 Hz; 4 = 50 Hz; 5 = 63 Hz; 6 = 80 Hz; 7 = 100 Hz; 8 = 125 Hz; 9 = 160 Hz; 10 = 200 Hz; 11 = 250 Hz; 12 = 315 Hz; 13 = 400 Hz; 14 = 500 Hz; 15 = 630 Hz; 16 = 800 Hz; 17 = 1 kHz; 18 = 1.25 kHz; 19 = 1.6 kHz; 20 = 2 kHz; 21 = 2.5 kHz; 22 = 3.15 kHz; 23 = 4 kHz; 24 = 5 kHz; 25 = 6.3 kHz; 26 = 8 kHz; 27 = 10 kHz; 28 = 12.5 kHz; 29 = 16 kHz |
| Mid gain | `lnout_eq.mid_gain` |  | -20–20 (shown -20 dB to +20 dB) |
| Mid Q | `lnout_eq.mid_q` |  | 0 = 0.5; 1 = 1; 2 = 2; 3 = 4; 4 = 8; 5 = 16 |
| High cut | `lnout_eq.high_cut` |  | 0 = 630 Hz; 1 = 800 Hz; 2 = 1 kHz; 3 = 1.25 kHz; 4 = 1.6 kHz; 5 = 2 kHz; 6 = 2.5 kHz; 7 = 3.15 kHz; 8 = 4 kHz; 9 = 5 kHz; 10 = 6.3 kHz; 11 = 8 kHz; 12 = 10 kHz; 13 = 12.5 kHz; 14 = 16 kHz; 15 = Flat |
| High gain | `lnout_eq.high_gain` |  | -20–20 (shown -20 dB to +20 dB) |

## USB & Pedals

### USB audio

| Setting | id | plugin | Values |
|---|---|---|---|
| Pre-FX out level | `usb.prefx_out_level` |  | 0–200 |
| Pre-FX in level | `usb.prefx_in_level` |  | 0–200 |
| Line out level | `usb.postfx_out_level` |  | 0–200 |
| Line in level | `usb.postfx_in_level` |  | 0–200 |
| Loopback | `usb.postfx_loopback` |  | 0 = Off, 1 = On |

### Foot volume (GA-FC)

| Setting | id | plugin | Values |
|---|---|---|---|
| Pre-FX level | `pre_fv.level` |  | 0–100 |
| Pre-FX min | `pre_fv.min` |  | 0–100 |
| Pre-FX max | `pre_fv.max` |  | 0–100 |
| Pre-FX curve | `pre_fv.curve` |  | 0 = Slow 1; 1 = Slow 2; 2 = Normal; 3 = Fast |
| Main level | `post_fv.level` |  | 0–100 |
| Main min | `post_fv.min` |  | 0–100 |
| Main max | `post_fv.max` |  | 0–100 |
| Main curve | `post_fv.curve` |  | 0 = Slow 1; 1 = Slow 2; 2 = Normal; 3 = Fast |

### Other

| Setting | id | plugin | Values |
|---|---|---|---|
| Speaker out polarity | `spout.polarity` |  | 0 = Normal, 1 = Inverse |
| Fletcher-Munson curve | `spout.fm_curve` |  | 0 = Off, 1 = On |
| Indicator peak hold | `pref.peak_hold` |  | 0 = Off, 1 = On |
| System tempo (BPM) | `tempo.bpm` | `tempo` | 40–250 |
