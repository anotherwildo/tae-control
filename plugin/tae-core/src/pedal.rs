//! `Controller`: keeps a connection to the unit on its own thread. The CLAP/VST3
//! plugin uses it, and Ouroboros Studio's engine uses it for the TAE pedal.
//!
//! ```no_run
//! use tae_core::pedal::{Controller, Cmd};
//! let tae = Controller::start_native("Ouroboros Studio");
//! tae.send(Cmd::SelectRig(2));                 // a scene calls up rig 3
//! tae.send(Cmd::Set("delay.sw", 1));           // a footswitch turns the delay on
//! let snap = tae.snapshot();                   // state for the web UI
//! println!("{:?} {:?}", snap.state, snap.rig_names);
//! ```

use crate::controls::CONTROLS;
use crate::link::{FakeLink, Link};
use crate::protocol as pr;
use crate::session::{Done, Event, Session, State};
use serde::{Deserialize, Serialize};
use std::collections::BTreeMap;
use std::sync::mpsc::{channel, Receiver, Sender};
use std::sync::{Arc, Mutex};
use std::thread::JoinHandle;
use std::time::{Duration, Instant};

#[derive(Clone, Debug)]
pub enum Cmd {
    /// Set a rig parameter of the rig being played ("delay.time", 400).
    Set(&'static str, i32),
    /// Play stored rig 0-9.
    SelectRig(usize),
    /// Store the rig being played in slot 0-9 under this name.
    WriteRig(usize, String),
    /// Read the rig being played again.
    ReadRig,
    /// Drop the connection and look for the unit again.
    Reconnect,
    /// Apply a saved scene: rig first, then any values.
    Scene(Scene),
    Shutdown,
}

/// What a pedal preset or a Studio scene stores.
#[derive(Clone, Debug, Default, PartialEq, Serialize, Deserialize)]
pub struct Scene {
    /// Stored rig 0-9 to call up first.
    pub rig: Option<usize>,
    /// Parameter id -> value, applied after the rig.
    pub values: BTreeMap<String, i32>,
}

#[derive(Clone, Debug)]
pub struct Snapshot {
    pub state: State,
    /// Plain-language status or error.
    pub message: String,
    pub port: Option<String>,
    pub version: String,
    pub rig_names: Vec<String>,
    pub ir_names: Vec<String>,
    pub current_rig: Option<usize>,
    /// Values of the rig being played, by parameter id (only `CONTROLS`).
    pub values: BTreeMap<&'static str, i32>,
    /// Goes up each time a rig has been (re)read from the unit.
    pub generation: u64,
}

impl Default for Snapshot {
    fn default() -> Self {
        Self {
            state: State::Offline,
            message: "Looking for the Tube Amp Expander…".into(),
            port: None,
            version: String::new(),
            rig_names: vec![String::new(); pr::NUM_RIGS],
            ir_names: vec![String::new(); pr::NUM_IR_SLOTS],
            current_rig: None,
            values: BTreeMap::new(),
            generation: 0,
        }
    }
}

pub struct Controller {
    tx: Sender<Cmd>,
    shared: Arc<Mutex<Snapshot>>,
    thread: Option<JoinHandle<()>>,
}

impl Controller {
    pub fn start(link: Box<dyn Link>) -> Self {
        let (tx, rx) = channel();
        let shared = Arc::new(Mutex::new(Snapshot::default()));
        let sh = shared.clone();
        let thread = std::thread::Builder::new()
            .name("tae-control".into())
            .spawn(move || Worker::new(link, rx, sh).run())
            .expect("start TAE thread");
        Self { tx, shared, thread: Some(thread) }
    }

    /// Connect the usual way for this computer: ALSA on Linux, CoreMIDI
    /// (through midir) on macOS. Shows why not if there's no MIDI.
    pub fn start_native(client_name: &str) -> Self {
        #[cfg(all(feature = "alsa", target_os = "linux"))]
        return Self::start_alsa(client_name);
        #[cfg(all(feature = "midir", not(all(feature = "alsa", target_os = "linux"))))]
        return Self::start_midir(client_name);
        #[allow(unreachable_code)]
        {
            let c = Self::start(Box::new(NoLink));
            c.shared.lock().unwrap().message = format!("{client_name}: built without MIDI");
            c
        }
    }

    /// Connect through midir (CoreMIDI on macOS), or show why not.
    #[cfg(feature = "midir")]
    pub fn start_midir(client_name: &str) -> Self {
        match crate::link::MidirLink::open(client_name) {
            Ok(l) => Self::start(Box::new(l)),
            Err(e) => {
                let c = Self::start(Box::new(NoLink));
                c.shared.lock().unwrap().message = e;
                c
            }
        }
    }

    /// Connect through ALSA, or show why not (the plugin still loads).
    #[cfg(all(feature = "alsa", target_os = "linux"))]
    pub fn start_alsa(client_name: &str) -> Self {
        match crate::link::AlsaLink::open(client_name) {
            Ok(l) => Self::start(Box::new(l)),
            Err(e) => {
                let c = Self::start(Box::new(NoLink));
                c.shared.lock().unwrap().message = e;
                c
            }
        }
    }

    pub fn start_demo() -> Self {
        Self::start(Box::new(FakeLink::default()))
    }

    pub fn send(&self, cmd: Cmd) {
        let _ = self.tx.send(cmd);
    }

    pub fn snapshot(&self) -> Snapshot {
        self.shared.lock().unwrap().clone()
    }
}

impl Drop for Controller {
    fn drop(&mut self) {
        let _ = self.tx.send(Cmd::Shutdown);
        if let Some(t) = self.thread.take() {
            let _ = t.join();
        }
    }
}

struct NoLink;
impl Link for NoLink {
    fn find_device(&mut self) -> Result<Option<String>, String> {
        Ok(None)
    }
    fn still_there(&mut self) -> bool {
        false
    }
    fn send(&mut self, _: &[u8]) {}
    fn receive(&mut self) -> Vec<Vec<u8>> {
        vec![]
    }
}

struct Worker {
    link: Box<dyn Link>,
    rx: Receiver<Cmd>,
    shared: Arc<Mutex<Snapshot>>,
    session: Session,
    found: bool,
    next_look: Instant,
    pending: Vec<Cmd>,
}

impl Worker {
    fn new(link: Box<dyn Link>, rx: Receiver<Cmd>, shared: Arc<Mutex<Snapshot>>) -> Self {
        Self { link, rx, shared, session: Session::new(), found: false, next_look: Instant::now(), pending: vec![] }
    }

    fn run(mut self) {
        loop {
            let now = Instant::now();
            if now >= self.next_look {
                self.next_look = now + Duration::from_secs(2);
                self.look_for_unit(now);
            }
            for m in self.link.receive() {
                self.session.feed(&m, now);
            }
            loop {
                match self.rx.try_recv() {
                    Ok(Cmd::Shutdown) | Err(std::sync::mpsc::TryRecvError::Disconnected) => {
                        self.session.disconnect(now);
                        self.flush();
                        return;
                    }
                    Ok(cmd) => self.pending.push(cmd),
                    Err(_) => break,
                }
            }
            if self.session.state == State::Ready {
                for cmd in std::mem::take(&mut self.pending) {
                    self.apply(cmd, now);
                }
            } else if self.pending.iter().any(|c| matches!(c, Cmd::Reconnect)) {
                self.pending.clear();
                self.found = false;
                self.next_look = now;
            }
            self.session.tick(now);
            self.flush();
            self.events();
            std::thread::sleep(Duration::from_millis(4));
        }
    }

    fn look_for_unit(&mut self, now: Instant) {
        if self.found {
            if !self.link.still_there() {
                self.found = false;
                self.session.disconnect(now);
                self.say(None, "The Tube Amp Expander was unplugged. Waiting for it…");
            }
            return;
        }
        match self.link.find_device() {
            Ok(Some(name)) => {
                self.found = true;
                self.shared.lock().unwrap().port = Some(name.clone());
                self.say(None, format!("Connecting to {name}…"));
                self.session.connect(now);
            }
            Ok(None) => self.say(None, "Looking for the Tube Amp Expander… Plug it in by USB and switch it on."),
            Err(e) => self.say(None, e),
        }
    }

    fn apply(&mut self, cmd: Cmd, now: Instant) {
        match cmd {
            Cmd::Set(id, v) => {
                if let Some(p) = pr::find(id) {
                    let rig = None;
                    if self.session.value(p, rig) != Some(v) {
                        self.session.set(p, v, rig, now);
                    }
                }
            }
            Cmd::SelectRig(r) if r < pr::NUM_RIGS => self.session.select_rig(r, now),
            Cmd::WriteRig(r, name) if r < pr::NUM_RIGS => self.session.write_rig(r, &name, now),
            Cmd::ReadRig => self.session.read_rig(now),
            Cmd::Reconnect => {
                self.session.disconnect(now);
                self.found = false;
                self.next_look = now;
            }
            Cmd::Scene(s) => {
                if let Some(r) = s.rig {
                    self.session.select_rig(r, now);
                }
                for (id, v) in s.values {
                    if let Some(p) = pr::find(&id) {
                        self.session.set(p, v, None, now);
                    }
                }
            }
            _ => {}
        }
    }

    fn flush(&mut self) {
        for m in self.session.take_outgoing() {
            self.link.send(&m);
        }
    }

    fn say(&self, state: Option<State>, msg: impl Into<String>) {
        let mut s = self.shared.lock().unwrap();
        if let Some(st) = state {
            s.state = st;
        }
        s.message = msg.into();
    }

    fn events(&mut self) {
        let evs = self.session.take_events();
        if evs.is_empty() {
            return;
        }
        let mut s = self.shared.lock().unwrap();
        for ev in evs {
            match ev {
                Event::State(st, why) => {
                    s.state = st;
                    s.message = match st {
                        State::Ready => format!("Connected · system program {}", self.session.version),
                        State::Connecting => "Reading the unit…".into(),
                        State::Failed => {
                            self.found = false;
                            why
                        }
                        State::Offline => s.message.clone(),
                    };
                }
                Event::Done(d) => {
                    if matches!(d, Done::RigLoaded | Done::Connected | Done::Written(_)) {
                        s.values = CONTROLS
                            .iter()
                            .filter_map(|c| self.session.value(c.def(), None).map(|v| (c.param, v)))
                            .collect();
                        s.current_rig = self.session.current_rig();
                        s.generation += 1;
                    }
                    if let Done::Written(r) = d {
                        s.current_rig = Some(r);
                        s.message = format!("Written to rig {}.", r + 1);
                    }
                    s.version = self.session.version.clone();
                    s.rig_names = self.session.rig_names.clone();
                    s.ir_names = self.session.ir_names.clone();
                }
            }
        }
    }
}
