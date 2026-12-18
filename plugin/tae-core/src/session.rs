//! Editor-mode conversation with the unit, ported from `taecontrol/device.py`.
//! No threads or I/O here: feed it incoming SysEx, call `tick` often, and
//! send whatever `take_outgoing` returns.

use crate::protocol::{self as pr, Area, ParamDef};
use crate::params;
use std::collections::{HashMap, VecDeque};
use std::time::{Duration, Instant};

pub const TIMEOUT: Duration = Duration::from_secs(3);
const GAP: Duration = Duration::from_millis(20);

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum State {
    Offline,
    Connecting,
    Ready,
    Failed,
}

/// Something the caller asked for has finished.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Done {
    Connected,
    RigLoaded,
    SystemLoaded,
    Written(usize),
}

#[derive(Clone, Debug, PartialEq)]
pub enum Event {
    State(State, String),
    Done(Done),
}

#[derive(Clone, Copy, Debug)]
enum Then {
    Nothing,
    Identity,
    CheckLevel,
    Version,
    RigName(usize),
    IrName(usize),
    Ready,
    Emit(Done),
}

#[derive(Clone, Copy, Debug)]
enum Job {
    Identity(Then),
    Read { start: u32, n: u32, then: Then },
    Call(Then),
}

pub struct Session {
    pub device: u8,
    pub state: State,
    pub version: String,
    pub rig_names: Vec<String>,
    pub ir_names: Vec<String>,
    mem: HashMap<u32, u8>,
    jobs: VecDeque<Job>,
    waiting: Option<(Job, Instant)>,
    out: VecDeque<Vec<u8>>,
    outgoing: Vec<Vec<u8>>,
    events: Vec<Event>,
    last_send: Option<Instant>,
}

impl Default for Session {
    fn default() -> Self {
        Self::new()
    }
}

impl Session {
    pub fn new() -> Self {
        Self {
            device: pr::DEFAULT_DEVICE,
            state: State::Offline,
            version: String::new(),
            rig_names: vec![String::new(); pr::NUM_RIGS],
            ir_names: vec![String::new(); pr::NUM_IR_SLOTS],
            mem: HashMap::new(),
            jobs: VecDeque::new(),
            waiting: None,
            out: VecDeque::new(),
            outgoing: Vec::new(),
            events: Vec::new(),
            last_send: None,
        }
    }

    pub fn take_outgoing(&mut self) -> Vec<Vec<u8>> {
        std::mem::take(&mut self.outgoing)
    }

    pub fn take_events(&mut self) -> Vec<Event> {
        std::mem::take(&mut self.events)
    }

    pub fn busy(&self) -> bool {
        !self.jobs.is_empty() || self.waiting.is_some() || !self.out.is_empty()
    }

    fn send(&mut self, m: Vec<u8>, now: Instant) {
        self.outgoing.push(m);
        self.last_send = Some(now);
    }

    fn set_state(&mut self, s: State, why: impl Into<String>) {
        self.state = s;
        self.events.push(Event::State(s, why.into()));
    }

    // ---------------------------------------------------------------- memory
    pub fn has(&self, start: u32, n: u32) -> bool {
        (0..n).all(|i| self.mem.contains_key(&(start + i)))
    }

    pub fn bytes(&self, start: u32, n: u32) -> Vec<u8> {
        (0..n).map(|i| *self.mem.get(&(start + i)).unwrap_or(&0)).collect()
    }

    pub fn value(&self, p: &ParamDef, rig: Option<usize>) -> Option<i32> {
        let a = p.address(rig);
        self.has(a, p.width() as u32).then(|| p.decode(&self.bytes(a, p.width() as u32)))
    }

    pub fn text(&self, p: &ParamDef, rig: Option<usize>) -> Option<String> {
        let a = p.address(rig);
        self.has(a, p.width() as u32).then(|| p.decode_text(&self.bytes(a, p.width() as u32)))
    }

    /// The rig the unit says it's playing (0-9), once system settings are read.
    pub fn current_rig(&self) -> Option<usize> {
        self.value(pr::system_param("setup.patch_number"), None).map(|v| v.clamp(0, 9) as usize)
    }

    fn poke(&mut self, start: u32, data: &[u8]) {
        for (i, b) in data.iter().enumerate() {
            self.mem.insert(start + i as u32, *b);
        }
    }

    // ------------------------------------------------------------- incoming
    pub fn feed(&mut self, msg: &[u8], now: Instant) {
        if pr::is_identity_reply(msg) {
            self.device = msg[2];
            if let Some((Job::Identity(then), _)) = self.waiting {
                self.waiting = None;
                self.finish(then, now);
            }
            return;
        }
        let Some((addr, data)) = pr::parse_dt1(msg) else { return };
        self.poke(addr, &data);
        if let Some((Job::Read { start, n, then }, _)) = self.waiting {
            if self.has(start, n) {
                self.waiting = None;
                self.finish(then, now);
            }
        }
    }

    fn finish(&mut self, then: Then, now: Instant) {
        match then {
            Then::Nothing => {}
            Then::Identity => {}
            Then::CheckLevel => {
                let lvl = self.mem.get(&pr::to_linear(pr::CMD_COMM_LEVEL)).copied();
                if lvl != Some(pr::COMM_LEVEL) {
                    self.fail(format!(
                        "The unit speaks editor protocol level {}, this plugin knows level {}. \
                         Update the unit to system program 3.00.",
                        lvl.map(|l| l.to_string()).unwrap_or("?".into()),
                        pr::COMM_LEVEL
                    ));
                    return;
                }
                let m = pr::editor_mode(true, self.device);
                self.send(m, now);
            }
            Then::Version => {
                let raw = self.bytes(pr::to_linear(pr::CMD_VERSION), 8);
                let v = String::from_utf8_lossy(&raw[..4]).trim().to_string();
                let b = String::from_utf8_lossy(&raw[4..]).trim().to_string();
                self.version = if b.is_empty() { v } else { format!("{v} (build {b})") };
            }
            Then::RigName(r) => {
                let p = pr::rig_param("com.name");
                self.rig_names[r] = self.text(p, Some(r)).unwrap_or_default();
            }
            Then::IrName(n) => {
                let raw = self.bytes(pr::ir_slot_base(n), pr::IR_NAME_LEN as u32);
                self.ir_names[n] = String::from_utf8_lossy(&raw).trim().to_string();
            }
            Then::Ready => self.set_state(State::Ready, ""),
            Then::Emit(d) => self.events.push(Event::Done(d)),
        }
        self.tick(now);
    }

    pub fn tick(&mut self, now: Instant) {
        if let Some((_, deadline)) = self.waiting {
            if now > deadline {
                self.fail("No reply from the Tube Amp Expander. Check the USB cable and that it's switched on.");
                return;
            }
            return;
        }
        if self.last_send.is_some_and(|t| now.duration_since(t) < GAP) {
            return;
        }
        if let Some(m) = self.out.pop_front() {
            self.send(m, now);
            return;
        }
        while let Some(job) = self.jobs.pop_front() {
            match job {
                Job::Call(then) => {
                    self.finish_inline(then);
                    continue;
                }
                Job::Identity(_) => self.send(pr::IDENTITY_REQUEST.to_vec(), now),
                Job::Read { start, n, .. } => {
                    for i in 0..n {
                        self.mem.remove(&(start + i));
                    }
                    let m = pr::rq1(pr::to_addr7(start), n, self.device);
                    self.send(m, now);
                }
            }
            self.waiting = Some((job, now + TIMEOUT));
            return;
        }
    }

    /// Like `finish` without re-entering `tick` (used inside the tick loop).
    fn finish_inline(&mut self, then: Then) {
        match then {
            Then::Ready => self.set_state(State::Ready, ""),
            Then::Emit(d) => self.events.push(Event::Done(d)),
            _ => {}
        }
    }

    fn fail(&mut self, why: impl Into<String>) {
        self.jobs.clear();
        self.out.clear();
        self.waiting = None;
        self.set_state(State::Failed, why);
    }

    fn read(&mut self, start: u32, n: u32, then: Then) {
        self.jobs.push_back(Job::Read { start, n, then });
    }

    // -------------------------------------------------------------- actions
    pub fn connect(&mut self, now: Instant) {
        self.jobs.clear();
        self.out.clear();
        self.waiting = None;
        self.mem.clear();
        self.set_state(State::Connecting, "");
        self.jobs.push_back(Job::Identity(Then::Identity));
        self.read(pr::to_linear(pr::CMD_COMM_LEVEL), 1, Then::CheckLevel);
        self.read(pr::to_linear(pr::CMD_VERSION), 8, Then::Version);
        let name = pr::rig_param("com.name");
        for r in 0..pr::NUM_RIGS {
            self.read(pr::rig_base(Some(r)) + name.offset, name.width() as u32, Then::RigName(r));
        }
        for n in 0..pr::NUM_IR_SLOTS {
            self.read(pr::ir_slot_base(n), pr::IR_NAME_LEN as u32, Then::IrName(n));
        }
        self.queue_area(Area::System, None, Then::Emit(Done::SystemLoaded));
        self.queue_area(Area::Rig, None, Then::Emit(Done::RigLoaded));
        self.jobs.push_back(Job::Call(Then::Ready));
        self.jobs.push_back(Job::Call(Then::Emit(Done::Connected)));
        self.tick(now);
    }

    pub fn disconnect(&mut self, now: Instant) {
        if self.state == State::Ready {
            let m = pr::editor_mode(false, self.device);
            self.send(m, now);
        }
        self.jobs.clear();
        self.out.clear();
        self.waiting = None;
        self.set_state(State::Offline, "");
    }

    fn queue_area(&mut self, area: Area, rig: Option<usize>, then: Then) {
        let (table, base) = match area {
            Area::System => (params::SYSTEM, 0),
            Area::Rig => (params::RIG, pr::rig_base(rig)),
        };
        for (start, n) in pr::blocks(table) {
            self.read(base + start, n, Then::Nothing);
        }
        self.jobs.push_back(Job::Call(then));
    }

    pub fn read_rig(&mut self, now: Instant) {
        self.queue_area(Area::Rig, None, Then::Emit(Done::RigLoaded));
        self.tick(now);
    }

    pub fn read_system(&mut self, now: Instant) {
        self.queue_area(Area::System, None, Then::Emit(Done::SystemLoaded));
        self.tick(now);
    }

    /// Queue an edit (no reply expected) and update our copy.
    pub fn set(&mut self, p: &ParamDef, value: i32, rig: Option<usize>, now: Instant) {
        let data = p.encode(value);
        self.poke(p.address(rig), &data);
        self.out.push_back(pr::dt1(pr::to_addr7(p.address(rig)), &data, self.device));
        self.tick(now);
    }

    pub fn set_text(&mut self, p: &ParamDef, s: &str, rig: Option<usize>, now: Instant) {
        let data = p.encode_text(s);
        self.poke(p.address(rig), &data);
        self.out.push_back(pr::dt1(pr::to_addr7(p.address(rig)), &data, self.device));
        self.tick(now);
    }

    /// Play stored rig 0-9 and read it into the edit buffer.
    pub fn select_rig(&mut self, rig: usize, now: Instant) {
        self.out.push_back(pr::select_rig(rig, self.device));
        let p = pr::system_param("setup.patch_number");
        self.poke(p.address(None), &p.encode(rig as i32));
        self.read_rig(now);
    }

    /// Store the edit buffer as rig 0-9 under `name`.
    pub fn write_rig(&mut self, rig: usize, name: &str, now: Instant) {
        let p = pr::rig_param("com.name");
        self.set_text(p, name, None, now);
        self.out.push_back(pr::write_rig(rig, self.device));
        self.read(pr::rig_base(Some(rig)) + p.offset, p.width() as u32, Then::RigName(rig));
        self.jobs.push_back(Job::Call(Then::Emit(Done::Written(rig))));
        self.tick(now);
    }
}

/// A pretend Tube Amp Expander that answers like the real one (demo mode and tests).
pub struct FakeUnit {
    pub mem: HashMap<u32, u8>,
    pub outbox: VecDeque<Vec<u8>>,
    pub editor_mode: bool,
}

impl Default for FakeUnit {
    fn default() -> Self {
        Self::new()
    }
}

impl FakeUnit {
    pub const NAMES: [&'static str; 10] = [
        "CLEAN PLEXI", "CRUNCH 4x12", "HIGH GAIN", "BLUES COMBO", "AMBIENT",
        "FOH TWEED", "LEAD BOOST", "BASS DI", "STUDIO V30", "QUIET NIGHT",
    ];

    pub fn new() -> Self {
        let mut u = Self { mem: HashMap::new(), outbox: VecDeque::new(), editor_mode: false };
        for p in params::SYSTEM {
            if !p.is_text() {
                u.put(p.address(None), &p.encode(p.default));
            }
        }
        let name = pr::rig_param("com.name");
        for r in 0..pr::NUM_RIGS {
            for p in params::RIG {
                let data = if p.is_text() { p.encode_text("") } else { p.encode(p.default) };
                u.put(p.address(Some(r)), &data);
            }
            u.put(name.address(Some(r)), &name.encode_text(Self::NAMES[r]));
            let cab = pr::rig_param("sim.preset_cab_type");
            u.put(cab.address(Some(r)), &cab.encode((r * 2 % 22) as i32));
        }
        u.copy_rig(pr::rig_base(Some(0)), pr::rig_base(None));
        for n in 0..pr::NUM_IR_SLOTS {
            let mut s = format!("USER IR {}", n + 1).into_bytes();
            s.resize(pr::IR_NAME_LEN, b' ');
            u.put(pr::ir_slot_base(n), &s);
        }
        u.mem.insert(pr::to_linear(pr::CMD_COMM_LEVEL), pr::COMM_LEVEL);
        u.put(pr::to_linear(pr::CMD_VERSION), b"3.00 040");
        u
    }

    fn put(&mut self, a: u32, d: &[u8]) {
        for (i, b) in d.iter().enumerate() {
            self.mem.insert(a + i as u32, *b);
        }
    }

    fn copy_rig(&mut self, src: u32, dst: u32) {
        let keys: Vec<u32> = self.mem.keys().copied().filter(|a| (src..src + 0x4000).contains(a)).collect();
        for a in keys {
            let v = self.mem[&a];
            self.mem.insert(dst + a - src, v);
        }
    }

    pub fn receive(&mut self, m: &[u8]) {
        if m == pr::IDENTITY_REQUEST {
            self.outbox.push_back(vec![0xF0, 0x7E, 0x10, 0x06, 0x02, 0x41, 0x59, 0x03, 0, 0, 0x03, 0, 0, 0, 0xF7]);
            return;
        }
        if let Some((start, n)) = pr::parse_rq1(m) {
            let mut c = 0;
            while c < n {
                let k = (n - c).min(128);
                let data: Vec<u8> = (0..k).map(|i| *self.mem.get(&(start + c + i)).unwrap_or(&0)).collect();
                self.outbox.push_back(pr::dt1(pr::to_addr7(start + c), &data, 0x10));
                c += k;
            }
            return;
        }
        let Some((addr, data)) = pr::parse_dt1(m) else { return };
        if addr == pr::to_linear(pr::CMD_EDITOR_MODE) {
            self.editor_mode = data[0] != 0;
        } else if addr == pr::to_linear(pr::CMD_RIG_SELECT) {
            let r = data[1] as usize;
            self.copy_rig(pr::rig_base(Some(r)), pr::rig_base(None));
            let p = pr::system_param("setup.patch_number");
            self.put(p.address(None), &p.encode(r as i32));
        } else if addr == pr::to_linear(pr::CMD_RIG_WRITE) {
            let r = data[1] as usize;
            self.copy_rig(pr::rig_base(None), pr::rig_base(Some(r)));
            self.outbox.push_back(m.to_vec());
        } else {
            self.put(addr, &data);
        }
    }
}
