//! Getting SysEx to and from the unit.

use crate::session::FakeUnit;
use std::collections::VecDeque;

/// Where the controller sends and receives SysEx.
pub trait Link: Send {
    /// Look for the unit and connect to it. Returns its port name if found.
    fn find_device(&mut self) -> Result<Option<String>, String>;
    /// Is the unit still there?
    fn still_there(&mut self) -> bool;
    fn send(&mut self, msg: &[u8]);
    /// Complete SysEx messages received since the last call.
    fn receive(&mut self) -> Vec<Vec<u8>>;
}

/// A simulated unit, for demo mode and tests.
pub struct FakeLink {
    pub unit: FakeUnit,
    inbox: VecDeque<Vec<u8>>,
}

impl Default for FakeLink {
    fn default() -> Self {
        Self { unit: FakeUnit::new(), inbox: VecDeque::new() }
    }
}

impl Link for FakeLink {
    fn find_device(&mut self) -> Result<Option<String>, String> {
        Ok(Some("WAZA Tube Amp Expander (demo)".into()))
    }
    fn still_there(&mut self) -> bool {
        true
    }
    fn send(&mut self, msg: &[u8]) {
        self.unit.receive(msg);
        self.inbox.extend(self.unit.outbox.drain(..));
    }
    fn receive(&mut self) -> Vec<Vec<u8>> {
        self.inbox.drain(..).collect()
    }
}

#[cfg(feature = "alsa")]
pub use alsa_link::AlsaLink;

#[cfg(feature = "alsa")]
mod alsa_link {
    use super::Link;
    use alsa::seq::{Addr, ClientIter, Event, EventType, PortCap, PortIter, PortSubscribe, PortType, Seq};
    use std::ffi::CString;

    /// The ALSA sequencer, which PipeWire and every Linux audio app share.
    pub struct AlsaLink {
        seq: Seq,
        me: Addr,
        /// Text to look for in the device's port name.
        pub match_name: String,
        dev: Option<Addr>,
        buf: Vec<u8>,
    }

    impl AlsaLink {
        pub fn open(client_name: &str) -> Result<Self, String> {
            let seq = Seq::open(None, None, true).map_err(|e| format!("No ALSA MIDI: {e}"))?;
            seq.set_client_name(&CString::new(client_name).unwrap()).map_err(|e| e.to_string())?;
            let caps = PortCap::READ | PortCap::SUBS_READ | PortCap::WRITE | PortCap::SUBS_WRITE;
            let port = seq
                .create_simple_port(&CString::new("TAE").unwrap(), caps, PortType::MIDI_GENERIC | PortType::APPLICATION)
                .map_err(|e| e.to_string())?;
            let me = Addr { client: seq.client_id().map_err(|e| e.to_string())?, port };
            Ok(Self { seq, me, match_name: "Tube Amp Expander".into(), dev: None, buf: Vec::new() })
        }

        fn locate(&self) -> Option<(Addr, String)> {
            let want = self.match_name.to_lowercase();
            for c in ClientIter::new(&self.seq) {
                let cname = c.get_name().unwrap_or("").to_string();
                for p in PortIter::new(&self.seq, c.get_client()) {
                    let pname = p.get_name().unwrap_or("").to_string();
                    let caps = p.get_capability();
                    let ok = caps.contains(PortCap::WRITE) && caps.contains(PortCap::READ);
                    let full = format!("{cname} {pname}").to_lowercase();
                    if ok && full.contains(&want) && c.get_client() != self.me.client {
                        return Some((p.addr(), format!("{cname}: {pname}")));
                    }
                }
            }
            None
        }

        fn subscribe(&self, sender: Addr, dest: Addr) -> bool {
            let Ok(s) = PortSubscribe::empty() else { return false };
            s.set_sender(sender);
            s.set_dest(dest);
            self.seq.subscribe_port(&s).is_ok() || {
                // already connected counts as connected
                alsa::seq::PortSubscribeIter::new(&self.seq, sender, alsa::seq::QuerySubsType::READ)
                    .any(|x| x.get_dest() == dest)
            }
        }
    }

    impl Link for AlsaLink {
        fn find_device(&mut self) -> Result<Option<String>, String> {
            let Some((addr, name)) = self.locate() else {
                self.dev = None;
                return Ok(None);
            };
            if !self.subscribe(addr, self.me) || !self.subscribe(self.me, addr) {
                return Err(format!("Found {name} but couldn't connect to it"));
            }
            self.dev = Some(addr);
            Ok(Some(name))
        }

        fn still_there(&mut self) -> bool {
            match (self.dev, self.locate()) {
                (Some(d), Some((a, _))) => d == a,
                _ => false,
            }
        }

        fn send(&mut self, msg: &[u8]) {
            if self.dev.is_none() {
                return;
            }
            let mut ev = Event::new_ext(EventType::Sysex, msg);
            ev.set_source(self.me.port);
            ev.set_subs();
            ev.set_direct();
            let _ = self.seq.event_output_direct(&mut ev);
        }

        fn receive(&mut self) -> Vec<Vec<u8>> {
            let mut out = Vec::new();
            let mut input = self.seq.input();
            while let Ok(ev) = input.event_input() {
                if ev.get_type() != EventType::Sysex {
                    continue;
                }
                let Some(chunk) = ev.get_ext() else { continue };
                // ALSA may split long messages: join the pieces back up.
                if chunk.first() == Some(&0xF0) {
                    self.buf.clear();
                }
                self.buf.extend_from_slice(chunk);
                if self.buf.last() == Some(&0xF7) && self.buf.first() == Some(&0xF0) {
                    out.push(std::mem::take(&mut self.buf));
                }
            }
            out
        }
    }

    // Seq isn't Send by default; it's only ever used from the controller thread.
    unsafe impl Send for AlsaLink {}
}
