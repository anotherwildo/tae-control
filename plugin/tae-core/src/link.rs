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

#[cfg(all(feature = "alsa", target_os = "linux"))]
pub use alsa_link::AlsaLink;

#[cfg(feature = "midir")]
pub use midir_link::MidirLink;

#[cfg(all(feature = "alsa", target_os = "linux"))]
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

#[cfg(feature = "midir")]
mod midir_link {
    use super::Link;
    use midir::{Ignore, MidiInput, MidiInputConnection, MidiOutput, MidiOutputConnection};
    use std::sync::{Arc, Mutex};

    /// MIDI through midir: CoreMIDI on macOS (the unit shows up as a USB MIDI device there too).
    pub struct MidirLink {
        name: String,
        /// Text to look for in the device's port name.
        pub match_name: String,
        out: Option<MidiOutputConnection>,
        input: Option<MidiInputConnection<()>>,
        bytes: Arc<Mutex<Vec<u8>>>,
        port: Option<String>,
    }

    impl MidirLink {
        pub fn open(client_name: &str) -> Result<Self, String> {
            // check MIDI is there at all, so the plugin can say why not
            MidiInput::new(client_name).map_err(|e| format!("No MIDI: {e}"))?;
            Ok(Self { name: client_name.into(), match_name: "Tube Amp Expander".into(), out: None, input: None, bytes: Arc::new(Mutex::new(Vec::new())), port: None })
        }

        fn matches(&self, port: &str) -> bool {
            port.to_lowercase().contains(&self.match_name.to_lowercase())
        }
    }

    impl Link for MidirLink {
        fn find_device(&mut self) -> Result<Option<String>, String> {
            let mo = MidiOutput::new(&self.name).map_err(|e| e.to_string())?;
            let Some(op) = mo.ports().into_iter().find(|p| mo.port_name(p).map(|n| self.matches(&n)).unwrap_or(false)) else { return Ok(None) };
            let name = mo.port_name(&op).unwrap_or_default();
            let mut mi = MidiInput::new(&self.name).map_err(|e| e.to_string())?;
            // the editor protocol is all SysEx, which midir ignores unless told otherwise
            mi.ignore(Ignore::None);
            let Some(ip) = mi.ports().into_iter().find(|p| mi.port_name(p).map(|n| self.matches(&n)).unwrap_or(false)) else { return Ok(None) };
            let bytes = self.bytes.clone();
            let input = mi
                .connect(&ip, "TAE in", move |_, msg, _| {
                    if let Ok(mut b) = bytes.lock() {
                        b.extend_from_slice(msg);
                    }
                }, ())
                .map_err(|e| e.to_string())?;
            let out = mo.connect(&op, "TAE out").map_err(|e| e.to_string())?;
            self.input = Some(input);
            self.out = Some(out);
            self.port = Some(name.clone());
            Ok(Some(name))
        }

        fn still_there(&mut self) -> bool {
            let Some(want) = self.port.clone() else { return false };
            let Ok(mo) = MidiOutput::new(&self.name) else { return false };
            let there = mo.ports().iter().any(|p| mo.port_name(p).map(|n| n == want).unwrap_or(false));
            if !there {
                self.input = None;
                self.out = None;
                self.port = None;
            }
            there
        }

        fn send(&mut self, msg: &[u8]) {
            if let Some(o) = self.out.as_mut() {
                let _ = o.send(msg);
            }
        }

        fn receive(&mut self) -> Vec<Vec<u8>> {
            let Ok(mut b) = self.bytes.lock() else { return vec![] };
            split_sysex(&mut b)
        }
    }

    /// Complete F0..F7 messages from a byte stream (CoreMIDI can split long
    /// SysEx across packets); anything incomplete stays for next time.
    pub fn split_sysex(buf: &mut Vec<u8>) -> Vec<Vec<u8>> {
        let mut out = vec![];
        loop {
            let Some(start) = buf.iter().position(|&b| b == 0xF0) else {
                buf.clear();
                break;
            };
            let Some(len) = buf[start..].iter().position(|&b| b == 0xF7) else {
                buf.drain(..start);
                break;
            };
            out.push(buf[start..=start + len].to_vec());
            buf.drain(..=start + len);
        }
        out
    }

    #[cfg(test)]
    mod tests {
        #[test]
        fn sysex_split_across_packets() {
            let mut b = vec![0xF8, 0xF0, 1, 2];
            assert!(super::split_sysex(&mut b).is_empty());
            b.extend_from_slice(&[3, 0xF7, 0xF0, 9, 0xF7, 0xF0]);
            let m = super::split_sysex(&mut b);
            assert_eq!(m, vec![vec![0xF0, 1, 2, 3, 0xF7], vec![0xF0, 9, 0xF7]]);
            assert_eq!(b, vec![0xF0]);
        }
    }
}
