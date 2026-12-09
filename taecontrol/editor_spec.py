"""What the rig editor and unit setup pages show: controls, labels and how
each value is displayed. Value lists follow the unit's own numbering."""
from __future__ import annotations

OFF_ON = ["Off", "On"]
EQ_FREQ = ["20 Hz", "25 Hz", "31.5 Hz", "40 Hz", "50 Hz", "63 Hz", "80 Hz", "100 Hz",
           "125 Hz", "160 Hz", "200 Hz", "250 Hz", "315 Hz", "400 Hz", "500 Hz", "630 Hz",
           "800 Hz", "1 kHz", "1.25 kHz", "1.6 kHz", "2 kHz", "2.5 kHz", "3.15 kHz",
           "4 kHz", "5 kHz", "6.3 kHz", "8 kHz", "10 kHz", "12.5 kHz", "16 kHz"]
LOW_CUT = ["Flat"] + EQ_FREQ[:17]
HIGH_CUT = EQ_FREQ[15:] + ["Flat"]           # 0-15
HIGH_CUT_FX = EQ_FREQ[15:29] + ["Flat"]      # 0-14 (delay and reverb)
EQ_Q = ["0.5", "1", "2", "4", "8", "16"]
RATIO = ["1:1", "1.2:1", "1.4:1", "1.6:1", "1.8:1", "2:1", "2.3:1", "2.6:1", "3:1",
         "3.5:1", "4:1", "5:1", "6:1", "8:1", "10:1", "12:1", "20:1", "∞:1"]
NOTES = ["1/32", "1/16T", "1/32D", "1/16", "1/8T", "1/16D", "1/8", "1/4T", "1/8D",
         "1/4", "1/2T", "1/4D", "1/2", "1/1T", "1/2D", "1/1", "1/1D", "2/1"]
CABS = ['4x12" Standard', '4x12" R-Fier', '4x12" Brit Stack', '4x12" Classic Stack',
        '4x12" for FOH', '4x10" Standard', '4x10" Super Combo', '4x10" Tweed Combo',
        '4x10" for FOH', '2x12" Standard', '2x12" Diamond Amp', '2x12" for FOH',
        '1x12" Standard', '1x12" Tweed Deluxe', '1x12" Deluxe Combo', '1x12" for FOH',
        '1x10" Standard', '1x10" for FOH', '1x8" Standard', '1x8" Mini Combo',
        '1x8" for FOH', '4x12" Green/V30']
CAB_ORDER = [0, 1, 2, 3, 21, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20]
MICS = ["DYN57", "DYN421", "CND451", "CND87", "Flat", "RBN121", "Blend A", "Blend B", "Blend C"]
MIC_ORDER = [0, 1, 2, 3, 5, 6, 7, 8, 4]
MIC_DIST = ["20 cm", "Medium", "Long"] + [f"{n} cm" for n in range(20)]
MIC_DIST_ORDER = list(range(3, 23)) + [0, 1, 2]
MIC_POS = ["Center"] + [f"{n} cm" for n in range(1, 11)]
ROOMS = ["Manual", "Anechoic", "Small room", "Big room", "Mid room A", "Mid room B"]
CH_OFF = ["Off"] + [f"Ch {n}" for n in range(1, 17)]
CC_OFF = ["Off"] + [f"CC#{n}" for n in range(1, 96)]


def ordered(labels, order=None):
    """[(value, label)] in the order the editor shows them."""
    order = order if order is not None else range(len(labels))
    return [(v, labels[v]) for v in order]


def db(v):
    return f"{v:+d} dB" if v else "0 dB"


def signed(v):
    return f"{v:+d}" if v else "0"


def delay_time(v):
    return f"{v} ms" if v <= 2000 else NOTES[min(v - 2001, len(NOTES) - 1)]


def seconds_tenths(v):
    return f"{v / 10:.1f} s"


def ms(v):
    return f"{v} ms"


# A control: (kind, param id, label, extra)
#   switch: extra = (off label, on label) or None
#   choice: extra = [(value, label)]
#   slider: extra = formatter or None
#   text:   extra = None
def S(pid, label, names=None):
    return ("switch", pid, label, names)


def C(pid, label, options):
    return ("choice", pid, label, options)


def N(pid, label, fmt=None):
    return ("slider", pid, label, fmt)


def _eq(prefix):
    return [
        ("PEQ", [
            S(f"{prefix}.sw", "EQ"),
            C(f"{prefix}.type", "Type", ordered(["Parametric", "Graphic"])),
            S(f"{prefix}.link", "Speaker/line link"),
            C(f"{prefix}.peq_low_cut", "Low cut", ordered(LOW_CUT)),
            N(f"{prefix}.peq_low_gain", "Low gain", db),
            C(f"{prefix}.peq_lmid_freq", "Low-mid freq", ordered(EQ_FREQ)),
            N(f"{prefix}.peq_lmid_gain", "Low-mid gain", db),
            C(f"{prefix}.peq_lmid_q", "Low-mid Q", ordered(EQ_Q)),
            C(f"{prefix}.peq_hmid_freq", "High-mid freq", ordered(EQ_FREQ)),
            N(f"{prefix}.peq_hmid_gain", "High-mid gain", db),
            C(f"{prefix}.peq_hmid_q", "High-mid Q", ordered(EQ_Q)),
            C(f"{prefix}.peq_high_cut", "High cut", ordered(HIGH_CUT)),
            N(f"{prefix}.peq_high_gain", "High gain", db),
            N(f"{prefix}.peq_level", "Level", db),
        ]),
        ("Graphic EQ", [
            N(f"{prefix}.geq_{b.lower()}_gain", b.replace("Hz", " Hz").replace("k ", " k"), db)
            for b in ("31Hz", "63Hz", "125Hz", "250Hz", "500Hz", "1kHz", "2kHz",
                      "4kHz", "8kHz", "16kHz")
        ] + [N(f"{prefix}.geq_level", "Level", db)]),
    ]


IR_SLOT_OPTIONS = [(n, f"User {n + 1}") for n in range(32)]   # names filled in live

RIG_PAGES = [
    ("Cab && Mic", [
        ("Cabinet", [
            S("sim.sw", "Cab/mic simulation"),
            C("sim.cab_sim_mode", "Source", [(0, "BOSS cabinet"), (1, "User IRs")]),
            C("sim.preset_cab_type", "BOSS cabinet", ordered(CABS, CAB_ORDER)),
            C("sim.room_type", "Room", ordered(ROOMS)),
            N("sim.direct_mix", "Direct mix"),
            S("sim.pre_mastering_eq_sw", "Pre-mastering EQ"),
            C("sim.pre_mastering_eq_type", "Pre-mastering type",
              [(0, "1"), (1, "2"), (2, "3")]),
        ]),
        ("Mic 1", [
            C("sim.mic1_type", "Mic", ordered(MICS, MIC_ORDER)),
            C("sim.mic1_dst", "Distance", ordered(MIC_DIST, MIC_DIST_ORDER)),
            C("sim.mic1_pos", "Position", ordered(MIC_POS)),
            N("sim.mic1_level", "Level"),
            S("sim.mic1_mute", "Mute"),
        ]),
        ("Mic 2", [
            C("sim.mic2_type", "Mic", ordered(MICS, MIC_ORDER)),
            C("sim.mic2_dst", "Distance", ordered(MIC_DIST, MIC_DIST_ORDER)),
            C("sim.mic2_pos", "Position", ordered(MIC_POS)),
            N("sim.mic2_level", "Level"),
            S("sim.mic2_mute", "Mute"),
        ]),
        ("User IRs", [
            C("sim.user_ir_a_type", "IR A", IR_SLOT_OPTIONS),
            N("sim.user_ir_a_level", "IR A level"),
            S("sim.user_ir_a_mute", "IR A mute"),
            S("sim.user_ir_a_phase", "IR A phase", ("Normal", "Inverse")),
            C("sim.user_ir_b_type", "IR B", IR_SLOT_OPTIONS),
            N("sim.user_ir_b_level", "IR B level"),
            S("sim.user_ir_b_mute", "IR B mute"),
            S("sim.user_ir_b_phase", "IR B phase", ("Normal", "Inverse")),
            N("sim.user_ir_time_alignment", "Time alignment"),
            S("sim.user_ir_mono_mix", "Mono mix"),
        ]),
    ]),
    ("Effects", [
        ("Compressor", [
            S("comp.sw", "Compressor"),
            C("comp.type", "Type", ordered(["Rack 160D", "Vintage Rack U"])),
            N("comp.threshold", "Threshold"),
            C("comp.ratio", "Ratio", ordered(RATIO)),
            N("comp.level", "Level"),
            N("comp.attack", "Attack"),
            N("comp.release", "Release"),
        ]),
        ("Delay", [
            S("delay.sw", "Delay"),
            C("delay.type", "Type", ordered(["Single", "Pan", "Stereo", "Analog", "SDE-3000"])),
            N("delay.time", "Time", delay_time),
            N("delay.feedback", "Feedback"),
            C("delay.high_cut", "High cut", ordered(HIGH_CUT_FX)),
            N("delay.effect_level", "Effect level"),
            N("delay.direct_mix", "Direct level"),
            N("delay.pan_tap_time", "Pan tap time"),
            N("delay.sde3k_mod_rate", "SDE-3000 mod rate"),
            N("delay.sde3k_mod_depth", "SDE-3000 mod depth"),
            S("delay.sde3k_mod_sw", "SDE-3000 modulation"),
            S("delay.sde3k_filter", "SDE-3000 filter"),
            S("delay.sde3k_range", "SDE-3000 range", ("8 kHz", "17 kHz")),
            S("delay.sde3k_phase", "SDE-3000 delay phase", ("Normal", "Inverse")),
            S("delay.sde3k_fb_phase", "SDE-3000 feedback phase", ("Normal", "Inverse")),
        ]),
        ("Reverb", [
            S("rev.sw", "Reverb"),
            C("rev.type", "Type", ordered(["Hall 1", "Hall 2", "Plate", "Room 1", "Room 2", "Spring"])),
            N("rev.time", "Time", seconds_tenths),
            N("rev.tone", "Tone", signed),
            N("rev.density", "Density"),
            N("rev.pre_delay", "Pre-delay", ms),
            C("rev.low_cut", "Low cut", ordered(LOW_CUT)),
            C("rev.high_cut", "High cut", ordered(HIGH_CUT_FX)),
            N("rev.low_damp", "Low damp", signed),
            N("rev.high_damp", "High damp", signed),
            N("rev.effect_level", "Effect level"),
            S("rev.spout_send", "Send to speaker out"),
            N("rev.spout_elevel", "Speaker effect level"),
            N("rev.spout_dlevel", "Speaker direct level"),
            S("rev.lnout_send", "Send to line out"),
            N("rev.lnout_elevel", "Line effect level"),
            N("rev.lnout_dlevel", "Line direct level"),
        ]),
    ]),
    ("Speaker EQ", _eq("spout_eq")),
    ("Line EQ", _eq("lnout_eq")),
    ("Outputs", [
        ("Levels", [
            N("spout.level", "Speaker out level"),
            S("spout.level_link", "Speaker level link"),
            N("lnout.level", "Line out level"),
            S("lnout.level_link", "Line level link"),
        ]),
        ("Rig", [
            S("pref.fx_loop", "FX loop"),
            S("pref.amp_ctl", "Amp control"),
            N("tempo.bpm", "Tempo (BPM)"),
            S("tr_suppress.sw", "Transient suppressor"),
            N("tr_suppress.high_reduction", "High reduction"),
        ]),
    ]),
]

SYSTEM_PAGES = [
    ("MIDI", [
        ("Channels", [
            C("midi.rx_ch", "Receive channel", ordered(CH_OFF)),
            S("midi.rx_omni", "Omni (all channels)"),
            C("midi.tx_ch", "Send channel", ordered(CH_OFF + ["Same as receive"])),
            C("midi.midi_in_thru", "MIDI IN thru", ordered(["Off", "MIDI OUT", "USB OUT", "USB/MIDI"])),
            C("midi.usb_in_thru", "USB IN thru", ordered(["Off", "MIDI OUT", "USB OUT", "USB/MIDI"])),
            C("midi.sync_clock", "Sync clock", ordered(["Auto", "Internal", "USB (auto)", "MIDI (auto)"])),
            S("midi.clock_out", "Clock out"),
        ]),
        ("Control change numbers the unit listens to", [
            C("midi.rx_cc_fx_loop", "FX loop", ordered(CC_OFF)),
            C("midi.rx_cc_amp_ctl", "Amp control", ordered(CC_OFF)),
            C("midi.rx_cc_comp", "Compressor", ordered(CC_OFF)),
            C("midi.rx_cc_delay", "Delay", ordered(CC_OFF)),
            C("midi.rx_cc_reverb", "Reverb", ordered(CC_OFF)),
            C("midi.rx_cc_spout_eq", "Speaker out solo/EQ", ordered(CC_OFF)),
            C("midi.rx_cc_lnout_eq", "Line out EQ", ordered(CC_OFF)),
            C("midi.tx_cc_fv_prefx", "Sends: pre-FX foot volume", ordered(CC_OFF)),
            C("midi.tx_cc_fv_main", "Sends: main foot volume", ordered(CC_OFF)),
        ]),
    ]),
    ("Global EQ", [
        ("Speaker out", [
            S("spout_eq.sw", "Global EQ"),
            S("spout_eq.link", "Link to line out"),
            C("spout_eq.low_cut", "Low cut", ordered(LOW_CUT)),
            N("spout_eq.low_gain", "Low gain", db),
            C("spout_eq.mid_freq", "Mid freq", ordered(EQ_FREQ)),
            N("spout_eq.mid_gain", "Mid gain", db),
            C("spout_eq.mid_q", "Mid Q", ordered(EQ_Q)),
            C("spout_eq.high_cut", "High cut", ordered(HIGH_CUT)),
            N("spout_eq.high_gain", "High gain", db),
        ]),
        ("Line out", [
            S("lnout_eq.sw", "Global EQ"),
            C("lnout_eq.low_cut", "Low cut", ordered(LOW_CUT)),
            N("lnout_eq.low_gain", "Low gain", db),
            C("lnout_eq.mid_freq", "Mid freq", ordered(EQ_FREQ)),
            N("lnout_eq.mid_gain", "Mid gain", db),
            C("lnout_eq.mid_q", "Mid Q", ordered(EQ_Q)),
            C("lnout_eq.high_cut", "High cut", ordered(HIGH_CUT)),
            N("lnout_eq.high_gain", "High gain", db),
        ]),
    ]),
    ("USB && Pedals", [
        ("USB audio", [
            N("usb.prefx_out_level", "Pre-FX out level"),
            N("usb.prefx_in_level", "Pre-FX in level"),
            N("usb.postfx_out_level", "Line out level"),
            N("usb.postfx_in_level", "Line in level"),
            S("usb.postfx_loopback", "Loopback"),
        ]),
        ("Foot volume (GA-FC)", [
            N("pre_fv.level", "Pre-FX level"),
            N("pre_fv.min", "Pre-FX min"),
            N("pre_fv.max", "Pre-FX max"),
            C("pre_fv.curve", "Pre-FX curve", ordered(["Slow 1", "Slow 2", "Normal", "Fast"])),
            N("post_fv.level", "Main level"),
            N("post_fv.min", "Main min"),
            N("post_fv.max", "Main max"),
            C("post_fv.curve", "Main curve", ordered(["Slow 1", "Slow 2", "Normal", "Fast"])),
        ]),
        ("Other", [
            S("spout.polarity", "Speaker out polarity", ("Normal", "Inverse")),
            S("spout.fm_curve", "Fletcher-Munson curve"),
            S("pref.peak_hold", "Indicator peak hold"),
            N("tempo.bpm", "System tempo (BPM)"),
        ]),
    ]),
]

PC_MAP_OPTIONS = [(0, "None")] + [(n, f"Rig {n}") for n in range(1, 11)]

# TAE Control's own CC settings -> the unit's receive CC parameters.
APP_CC_TO_UNIT = {
    "fx_loop": "midi.rx_cc_fx_loop",
    "amp_ctl1": "midi.rx_cc_amp_ctl",
    "compressor": "midi.rx_cc_comp",
    "delay": "midi.rx_cc_delay",
    "reverb": "midi.rx_cc_reverb",
    "solo": "midi.rx_cc_spout_eq",
    "eq": "midi.rx_cc_lnout_eq",
}


def all_param_ids(pages):
    for _, groups in pages:
        for _, controls in groups:
            for c in controls:
                yield c[1]
