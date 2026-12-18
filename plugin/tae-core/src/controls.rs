//! The controls a TAE pedal or plugin shows: which unit parameters, their
//! labels, and how values read. Lists follow `taecontrol/editor_spec.py`.

#[derive(Clone, Copy, Debug)]
pub enum Look {
    Switch,
    /// Value list in the unit's numbering, shown in `order`.
    Choice(&'static [&'static str], Option<&'static [i32]>),
    Number(Unit),
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Unit {
    Plain,
    Db,
    Signed,
    Ms,
    DelayTime,
    TenthsSec,
    Bpm,
}

#[derive(Debug)]
pub struct Control {
    /// Stable id for hosts and saved projects ("delay_time").
    pub key: &'static str,
    /// The unit parameter ("delay.time").
    pub param: &'static str,
    pub label: &'static str,
    pub section: &'static str,
    pub look: Look,
}

pub const CABS: &[&str] = &[
    "4x12 Standard", "4x12 R-Fier", "4x12 Brit Stack", "4x12 Classic Stack", "4x12 for FOH",
    "4x10 Standard", "4x10 Super Combo", "4x10 Tweed Combo", "4x10 for FOH", "2x12 Standard",
    "2x12 Diamond Amp", "2x12 for FOH", "1x12 Standard", "1x12 Tweed Deluxe", "1x12 Deluxe Combo",
    "1x12 for FOH", "1x10 Standard", "1x10 for FOH", "1x8 Standard", "1x8 Mini Combo",
    "1x8 for FOH", "4x12 Green/V30",
];
pub const CAB_ORDER: &[i32] = &[0, 1, 2, 3, 21, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20];
pub const MICS: &[&str] = &["DYN57", "DYN421", "CND451", "CND87", "Flat", "RBN121", "Blend A", "Blend B", "Blend C"];
pub const MIC_ORDER: &[i32] = &[0, 1, 2, 3, 5, 6, 7, 8, 4];
pub const ROOMS: &[&str] = &["Manual", "Anechoic", "Small room", "Big room", "Mid room A", "Mid room B"];
pub const SOURCES: &[&str] = &["BOSS cabinet", "User IRs"];
pub const COMP_TYPES: &[&str] = &["Rack 160D", "Vintage Rack U"];
pub const DELAY_TYPES: &[&str] = &["Single", "Pan", "Stereo", "Analog", "SDE-3000"];
pub const REVERB_TYPES: &[&str] = &["Hall 1", "Hall 2", "Plate", "Room 1", "Room 2", "Spring"];
pub const NOTES: &[&str] = &[
    "1/32", "1/16T", "1/32D", "1/16", "1/8T", "1/16D", "1/8", "1/4T", "1/8D", "1/4", "1/2T", "1/4D",
    "1/2", "1/1T", "1/2D", "1/1", "1/1D", "2/1",
];
pub const IR_SLOTS: &[&str] = &[
    "User 1", "User 2", "User 3", "User 4", "User 5", "User 6", "User 7", "User 8", "User 9", "User 10",
    "User 11", "User 12", "User 13", "User 14", "User 15", "User 16", "User 17", "User 18", "User 19",
    "User 20", "User 21", "User 22", "User 23", "User 24", "User 25", "User 26", "User 27", "User 28",
    "User 29", "User 30", "User 31", "User 32",
];

const fn c(key: &'static str, param: &'static str, label: &'static str, section: &'static str, look: Look) -> Control {
    Control { key, param, label, section, look }
}
use Look::*;
use Unit::*;

pub static CONTROLS: &[Control] = &[
    c("sim_on", "sim.sw", "Cab/mic sim", "Cab & Mic", Switch),
    c("cab_source", "sim.cab_sim_mode", "Source", "Cab & Mic", Choice(SOURCES, None)),
    c("cab", "sim.preset_cab_type", "Cabinet", "Cab & Mic", Choice(CABS, Some(CAB_ORDER))),
    c("room", "sim.room_type", "Room", "Cab & Mic", Choice(ROOMS, None)),
    c("mic1", "sim.mic1_type", "Mic 1", "Cab & Mic", Choice(MICS, Some(MIC_ORDER))),
    c("mic1_level", "sim.mic1_level", "Mic 1 level", "Cab & Mic", Number(Plain)),
    c("mic2", "sim.mic2_type", "Mic 2", "Cab & Mic", Choice(MICS, Some(MIC_ORDER))),
    c("mic2_level", "sim.mic2_level", "Mic 2 level", "Cab & Mic", Number(Plain)),
    c("ir_a", "sim.user_ir_a_type", "IR A", "Cab & Mic", Choice(IR_SLOTS, None)),
    c("ir_a_level", "sim.user_ir_a_level", "IR A level", "Cab & Mic", Number(Plain)),
    c("ir_b", "sim.user_ir_b_type", "IR B", "Cab & Mic", Choice(IR_SLOTS, None)),
    c("ir_b_level", "sim.user_ir_b_level", "IR B level", "Cab & Mic", Number(Plain)),
    c("direct_mix", "sim.direct_mix", "Direct mix", "Cab & Mic", Number(Plain)),
    c("comp_on", "comp.sw", "Compressor", "Compressor", Switch),
    c("comp_type", "comp.type", "Type", "Compressor", Choice(COMP_TYPES, None)),
    c("comp_threshold", "comp.threshold", "Threshold", "Compressor", Number(Plain)),
    c("comp_level", "comp.level", "Level", "Compressor", Number(Plain)),
    c("delay_on", "delay.sw", "Delay", "Delay", Switch),
    c("delay_type", "delay.type", "Type", "Delay", Choice(DELAY_TYPES, None)),
    c("delay_time", "delay.time", "Time", "Delay", Number(DelayTime)),
    c("delay_feedback", "delay.feedback", "Feedback", "Delay", Number(Plain)),
    c("delay_level", "delay.effect_level", "Effect level", "Delay", Number(Plain)),
    c("reverb_on", "rev.sw", "Reverb", "Reverb", Switch),
    c("reverb_type", "rev.type", "Type", "Reverb", Choice(REVERB_TYPES, None)),
    c("reverb_time", "rev.time", "Time", "Reverb", Number(TenthsSec)),
    c("reverb_tone", "rev.tone", "Tone", "Reverb", Number(Signed)),
    c("reverb_level", "rev.effect_level", "Effect level", "Reverb", Number(Plain)),
    c("spk_eq_on", "spout_eq.sw", "Speaker EQ", "Output", Switch),
    c("line_eq_on", "lnout_eq.sw", "Line EQ", "Output", Switch),
    c("spk_level", "spout.level", "Speaker level", "Output", Number(Plain)),
    c("line_level", "lnout.level", "Line level", "Output", Number(Plain)),
    c("fx_loop", "pref.fx_loop", "FX loop", "Output", Switch),
    c("amp_ctl", "pref.amp_ctl", "Amp control", "Output", Switch),
    c("tr_suppress", "tr_suppress.sw", "Transient suppressor", "Output", Switch),
    c("tempo", "tempo.bpm", "Tempo", "Output", Number(Bpm)),
];

pub fn by_key(key: &str) -> Option<&'static Control> {
    CONTROLS.iter().find(|c| c.key == key)
}

impl Control {
    pub fn def(&self) -> &'static crate::protocol::ParamDef {
        crate::protocol::find(self.param).unwrap_or_else(|| panic!("unknown param {}", self.param))
    }

    /// Values in the order a menu should list them.
    pub fn choices(&self) -> Vec<(i32, &'static str)> {
        match self.look {
            Choice(labels, Some(order)) => order.iter().map(|&v| (v, labels[v as usize])).collect(),
            Choice(labels, None) => labels.iter().enumerate().map(|(i, l)| (i as i32, *l)).collect(),
            Switch => vec![(0, "Off"), (1, "On")],
            Number(_) => vec![],
        }
    }

    /// The inverse of `show`: "120 BPM", "+3 dB", "0.4 s", "1/8D", "4x12 Standard".
    pub fn parse(&self, text: &str) -> Option<i32> {
        let t = text.trim();
        if let Some((v, _)) = self.choices().into_iter().find(|(_, l)| l.eq_ignore_ascii_case(t)) {
            return Some(v);
        }
        if let Number(DelayTime) = self.look {
            if let Some(i) = NOTES.iter().position(|n| n.eq_ignore_ascii_case(t)) {
                return Some(2001 + i as i32);
            }
        }
        let num: String = t.chars().take_while(|c| c.is_ascii_digit() || matches!(c, '+' | '-' | '.')).collect();
        let f: f32 = num.parse().ok()?;
        let v = match self.look {
            Number(TenthsSec) => (f * 10.0).round() as i32,
            _ => f.round() as i32,
        };
        let d = self.def();
        Some(v.clamp(d.lo, d.hi))
    }

    pub fn show(&self, v: i32) -> String {
        match self.look {
            Switch => if v != 0 { "On" } else { "Off" }.into(),
            Choice(labels, _) => labels.get(v as usize).map(|s| s.to_string()).unwrap_or_else(|| format!("({v})")),
            Number(u) => match u {
                Plain => v.to_string(),
                Bpm => format!("{v} BPM"),
                Db => if v == 0 { "0 dB".into() } else { format!("{v:+} dB") },
                Signed => if v == 0 { "0".into() } else { format!("{v:+}") },
                Ms => format!("{v} ms"),
                TenthsSec => format!("{:.1} s", v as f32 / 10.0),
                DelayTime => {
                    if v <= 2000 { format!("{v} ms") } else { NOTES[((v - 2001) as usize).min(NOTES.len() - 1)].into() }
                }
            },
        }
    }
}
