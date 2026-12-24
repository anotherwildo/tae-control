//! TAE Control as a CLAP/VST3 plugin. The audio passes straight through: the
//! plugin is a remote control for the Tube Amp Expander, with its rig and main
//! settings as parameters the DAW can automate and save with the project.

mod gui;

use nih_plug::params::persist::PersistentField;
use nih_plug::prelude::*;
use nih_plug_egui::EguiState;
use parking_lot::Mutex;
use std::collections::{BTreeMap, BTreeSet};
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::Arc;
use std::time::Duration;
use tae_core::controls::{Control, Look, CONTROLS};
use tae_core::{Cmd, Controller, State};

const GENERIC: &[&str] = &["Type", "Level", "Time", "Feedback", "Effect level", "Threshold", "Tone"];

pub enum P {
    Bool(BoolParam),
    Int(IntParam),
}

impl P {
    fn value(&self) -> i32 {
        match self {
            P::Bool(b) => b.value() as i32,
            P::Int(i) => i.value(),
        }
    }
    fn ptr(&self) -> ParamPtr {
        match self {
            P::Bool(b) => b.as_ptr(),
            P::Int(i) => i.as_ptr(),
        }
    }
}

pub struct TaeParams {
    pub editor_state: Arc<EguiState>,
    pub rig: IntParam,
    /// One per `CONTROLS` entry, same order.
    pub controls: Vec<P>,
    /// Settings changed in this plugin; sent again when the project reopens.
    pub touched: Mutex<BTreeSet<String>>,
    pub rig_names: Arc<Mutex<Vec<String>>>,
}

fn name_for(c: &Control) -> String {
    if GENERIC.contains(&c.label) {
        format!("{} {}", c.section, c.label.to_lowercase())
    } else {
        c.label.to_string()
    }
}

impl TaeParams {
    fn new(rig_names: Arc<Mutex<Vec<String>>>) -> Self {
        let names = rig_names.clone();
        let rig = IntParam::new("Rig", 1, IntRange::Linear { min: 1, max: 10 })
            .with_value_to_string(Arc::new(move |v| {
                let n = names.lock().get((v - 1) as usize).cloned().unwrap_or_default();
                if n.is_empty() { format!("{v}") } else { format!("{v}: {n}") }
            }))
            .with_string_to_value(Arc::new(|s| s.split(':').next()?.trim().parse().ok()));
        let controls = CONTROLS
            .iter()
            .map(|c| {
                let d = c.def();
                match c.look {
                    Look::Switch => P::Bool(BoolParam::new(name_for(c), d.default != 0)),
                    _ => {
                        let show: Arc<dyn Fn(i32) -> String + Send + Sync> = Arc::new(move |v| c.show(v));
                        let parse: Arc<dyn Fn(&str) -> Option<i32> + Send + Sync> = Arc::new(move |s: &str| c.parse(s));
                        P::Int(
                            IntParam::new(name_for(c), d.default.clamp(d.lo, d.hi), IntRange::Linear { min: d.lo, max: d.hi })
                                .with_value_to_string(show)
                                .with_string_to_value(parse),
                        )
                    }
                }
            })
            .collect();
        Self {
            editor_state: EguiState::from_size(gui::WIDTH, gui::HEIGHT),
            rig,
            controls,
            touched: Mutex::new(BTreeSet::new()),
            rig_names,
        }
    }

    pub fn get(&self, key: &str) -> Option<&P> {
        CONTROLS.iter().position(|c| c.key == key).map(|i| &self.controls[i])
    }
}

unsafe impl Params for TaeParams {
    fn param_map(&self) -> Vec<(String, ParamPtr, String)> {
        let mut v = vec![("rig".to_string(), self.rig.as_ptr(), String::new())];
        for (c, p) in CONTROLS.iter().zip(&self.controls) {
            v.push((c.key.to_string(), p.ptr(), c.section.to_string()));
        }
        v
    }

    fn serialize_fields(&self) -> BTreeMap<String, String> {
        let mut m = BTreeMap::new();
        if let Ok(s) = self.editor_state.map(serde_json::to_string) {
            m.insert("editor-state".into(), s);
        }
        if let Ok(s) = serde_json::to_string(&*self.touched.lock()) {
            m.insert("touched".into(), s);
        }
        m
    }

    fn deserialize_fields(&self, f: &BTreeMap<String, String>) {
        if let Some(s) = f.get("editor-state").and_then(|s| serde_json::from_str::<EguiState>(s).ok()) {
            self.editor_state.set(s);
        }
        if let Some(t) = f.get("touched").and_then(|s| serde_json::from_str::<BTreeSet<String>>(s).ok()) {
            *self.touched.lock() = t;
        }
    }
}

pub struct Shared {
    pub tae: Controller,
    pub params: Arc<TaeParams>,
    stop: AtomicBool,
}

pub struct TaePlugin {
    params: Arc<TaeParams>,
    shared: Arc<Shared>,
    sync: Option<std::thread::JoinHandle<()>>,
}

impl Default for TaePlugin {
    fn default() -> Self {
        let names = Arc::new(Mutex::new(vec![String::new(); 10]));
        let params = Arc::new(TaeParams::new(names));
        let tae = if std::env::var_os("TAE_DEMO").is_some() {
            Controller::start_demo()
        } else {
            Controller::start_native("TAE Control plugin")
        };
        let shared = Arc::new(Shared { tae, params: params.clone(), stop: AtomicBool::new(false) });
        Self { params, shared, sync: None }
    }
}

/// Watches the parameters and sends whatever the host or the window changed.
fn sync_loop(sh: Arc<Shared>) {
    let n = CONTROLS.len();
    let mut seen: Vec<Option<i32>> = vec![None; n];
    let mut seen_rig: Option<i32> = None;
    let mut was_ready = false;
    while !sh.stop.load(Ordering::Relaxed) {
        let snap = sh.tae.snapshot();
        *sh.params.rig_names.lock() = snap.rig_names.clone();
        let ready = snap.state == State::Ready && snap.generation > 0;
        let p = &sh.params;
        if ready && !was_ready {
            // Project reopened or unit plugged in: recall what this project set.
            let touched = p.touched.lock().clone();
            if touched.contains("rig") {
                sh.tae.send(Cmd::SelectRig((p.rig.value() - 1) as usize));
            }
            for (c, prm) in CONTROLS.iter().zip(&p.controls) {
                if touched.contains(c.key) && snap.values.get(c.param) != Some(&prm.value()) {
                    sh.tae.send(Cmd::Set(c.param, prm.value()));
                }
            }
        }
        was_ready = ready;
        let rig = p.rig.value();
        if seen_rig != Some(rig) {
            if seen_rig.is_some() && ready && snap.current_rig != Some((rig - 1) as usize) {
                p.touched.lock().insert("rig".into());
                sh.tae.send(Cmd::SelectRig((rig - 1) as usize));
            }
            seen_rig = Some(rig);
        }
        for (i, (c, prm)) in CONTROLS.iter().zip(&p.controls).enumerate() {
            let v = prm.value();
            if seen[i] == Some(v) {
                continue;
            }
            let first = seen[i].is_none();
            seen[i] = Some(v);
            if first || !ready {
                continue;
            }
            // Equal to the unit means the window followed the unit: nothing to send.
            if snap.values.get(c.param) != Some(&v) {
                p.touched.lock().insert(c.key.into());
                sh.tae.send(Cmd::Set(c.param, v));
            }
        }
        std::thread::sleep(Duration::from_millis(15));
    }
}

impl Plugin for TaePlugin {
    const NAME: &'static str = "Ouroboros TAE Control";
    const VENDOR: &'static str = "William Maitland";
    const URL: &'static str = "https://github.com/anotherwildo/tae-control";
    const EMAIL: &'static str = "";
    const VERSION: &'static str = env!("CARGO_PKG_VERSION");

    const AUDIO_IO_LAYOUTS: &'static [AudioIOLayout] = &[
        AudioIOLayout {
            main_input_channels: NonZeroU32::new(2),
            main_output_channels: NonZeroU32::new(2),
            ..AudioIOLayout::const_default()
        },
        AudioIOLayout {
            main_input_channels: NonZeroU32::new(1),
            main_output_channels: NonZeroU32::new(1),
            ..AudioIOLayout::const_default()
        },
    ];

    const MIDI_INPUT: MidiConfig = MidiConfig::None;
    const MIDI_OUTPUT: MidiConfig = MidiConfig::None;
    const SAMPLE_ACCURATE_AUTOMATION: bool = false;

    type SysExMessage = ();
    type BackgroundTask = ();

    fn params(&self) -> Arc<dyn Params> {
        self.params.clone()
    }

    fn editor(&mut self, _executor: AsyncExecutor<Self>) -> Option<Box<dyn Editor>> {
        gui::create(self.shared.clone(), self.params.editor_state.clone())
    }

    fn initialize(&mut self, _l: &AudioIOLayout, _c: &BufferConfig, _ctx: &mut impl InitContext<Self>) -> bool {
        if self.sync.is_none() {
            let sh = self.shared.clone();
            self.sync = std::thread::Builder::new().name("tae-sync".into()).spawn(move || sync_loop(sh)).ok();
        }
        true
    }

    fn process(&mut self, _buffer: &mut Buffer, _aux: &mut AuxiliaryBuffers, _ctx: &mut impl ProcessContext<Self>) -> ProcessStatus {
        // Audio passes through unchanged; the unit does the sound.
        ProcessStatus::Normal
    }
}

impl Drop for TaePlugin {
    fn drop(&mut self) {
        self.shared.stop.store(true, Ordering::Relaxed);
        if let Some(t) = self.sync.take() {
            let _ = t.join();
        }
    }
}

impl ClapPlugin for TaePlugin {
    const CLAP_ID: &'static str = "net.williammaitland.tae-control";
    const CLAP_DESCRIPTION: Option<&'static str> = Some("Control the BOSS WAZA Tube Amp Expander: rigs, cab and mic, effects and EQ");
    const CLAP_MANUAL_URL: Option<&'static str> = Some(Self::URL);
    const CLAP_SUPPORT_URL: Option<&'static str> = Some(Self::URL);
    const CLAP_FEATURES: &'static [ClapFeature] = &[ClapFeature::AudioEffect, ClapFeature::Utility, ClapFeature::Stereo, ClapFeature::Mono];
}

impl Vst3Plugin for TaePlugin {
    const VST3_CLASS_ID: [u8; 16] = *b"TAEControlWaza01";
    const VST3_SUBCATEGORIES: &'static [Vst3SubCategory] = &[Vst3SubCategory::Fx, Vst3SubCategory::Tools];
}

nih_export_clap!(TaePlugin);
nih_export_vst3!(TaePlugin);
