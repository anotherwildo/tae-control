//! The Tube Amp Expander's editor protocol (Roland DT1/RQ1 SysEx), ported from
//! `taecontrol/protocol.py`. See that file for the background.

pub const MODEL: [u8; 4] = [0x00, 0x00, 0x00, 0x59];
pub const DEFAULT_DEVICE: u8 = 0x10;
pub const COMM_LEVEL: u8 = 2;
pub const NUM_RIGS: usize = 10;
pub const NUM_IR_SLOTS: usize = 32;
pub const IR_NAME_LEN: usize = 32;

pub const CMD_COMM_LEVEL: u32 = 0x7F00_0000;
pub const CMD_EDITOR_MODE: u32 = 0x7F00_0001;
pub const CMD_VERSION: u32 = 0x7F00_0010;
pub const CMD_RIG_SELECT: u32 = 0x7F00_0100;
pub const CMD_RIG_WRITE: u32 = 0x7F00_0104;
pub const TEMP_RIG: u32 = 0x1000_0000;
pub const IDENTITY_REQUEST: [u8; 6] = [0xF0, 0x7E, 0x7F, 0x06, 0x01, 0xF7];

const DT1: u8 = 0x12;
const RQ1: u8 = 0x11;

/// 10 01 00 7F style address -> plain number.
pub const fn to_linear(a: u32) -> u32 {
    ((a >> 24) & 0x7F) << 21 | ((a >> 16) & 0x7F) << 14 | ((a >> 8) & 0x7F) << 7 | (a & 0x7F)
}

pub const fn to_addr7(l: u32) -> u32 {
    ((l >> 21) & 0x7F) << 24 | ((l >> 14) & 0x7F) << 16 | ((l >> 7) & 0x7F) << 8 | (l & 0x7F)
}

/// Linear base of a stored rig 0-9, or the rig being played (`None`).
pub fn rig_base(rig: Option<usize>) -> u32 {
    match rig {
        None => to_linear(TEMP_RIG),
        Some(r) => to_linear(TEMP_RIG + 0x10000 * (r as u32 + 1)),
    }
}

pub fn ir_slot_base(slot: usize) -> u32 {
    to_linear(0x6040_0000 + 0x10000 * slot as u32)
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Area {
    System,
    Rig,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Kind {
    /// One 7-bit byte.
    Byte,
    /// A number split over this many 4-bit nibbles.
    Nibbles(u8),
    /// ASCII text of this length.
    Text(u8),
}

#[derive(Debug)]
pub struct ParamDef {
    pub area: Area,
    /// "block.key", the same ids as the Python app.
    pub id: &'static str,
    /// Linear offset from the area's base.
    pub offset: u32,
    pub kind: Kind,
    pub lo: i32,
    pub hi: i32,
    /// Stored value = shown value + vofs.
    pub vofs: i32,
    pub default: i32,
}

impl ParamDef {
    pub fn width(&self) -> usize {
        match self.kind {
            Kind::Byte => 1,
            Kind::Nibbles(n) | Kind::Text(n) => n as usize,
        }
    }

    pub fn is_text(&self) -> bool {
        matches!(self.kind, Kind::Text(_))
    }

    pub fn encode(&self, value: i32) -> Vec<u8> {
        let v = value.clamp(self.lo, self.hi) + self.vofs;
        match self.kind {
            Kind::Byte => vec![(v & 0x7F) as u8],
            Kind::Nibbles(n) => (0..n).map(|i| ((v >> (4 * (n - 1 - i) as i32)) & 0x0F) as u8).collect(),
            Kind::Text(n) => vec![b' '; n as usize],
        }
    }

    pub fn encode_text(&self, s: &str) -> Vec<u8> {
        let w = self.width();
        let mut out: Vec<u8> = s.chars().take(w).map(|c| if (' '..='~').contains(&c) { c as u8 } else { b'?' }).collect();
        out.resize(w, b' ');
        out
    }

    pub fn decode(&self, data: &[u8]) -> i32 {
        let raw = match self.kind {
            Kind::Byte => data[0] as i32,
            Kind::Nibbles(n) => data[..n as usize].iter().fold(0i32, |a, b| (a << 4) | (b & 0x0F) as i32),
            Kind::Text(_) => 0,
        };
        raw - self.vofs
    }

    pub fn decode_text(&self, data: &[u8]) -> String {
        String::from_utf8_lossy(&data[..self.width().min(data.len())]).trim_end().to_string()
    }

    /// Linear address of this parameter in a rig (None = the one playing).
    pub fn address(&self, rig: Option<usize>) -> u32 {
        match self.area {
            Area::System => self.offset,
            Area::Rig => rig_base(rig) + self.offset,
        }
    }
}

pub fn find(id: &str) -> Option<&'static ParamDef> {
    crate::params::RIG.iter().chain(crate::params::SYSTEM.iter()).find(|p| p.id == id)
}

pub fn rig_param(id: &str) -> &'static ParamDef {
    crate::params::RIG.iter().find(|p| p.id == id).unwrap_or_else(|| panic!("no rig param {id}"))
}

pub fn system_param(id: &str) -> &'static ParamDef {
    crate::params::SYSTEM.iter().find(|p| p.id == id).unwrap_or_else(|| panic!("no system param {id}"))
}

/// (linear start, length) of each block of an area, for reading it with RQ1s.
pub fn blocks(params: &'static [ParamDef]) -> Vec<(u32, u32)> {
    let mut out: Vec<(String, u32, u32)> = Vec::new();
    for p in params {
        let block = p.id.split('.').next().unwrap().to_string();
        let end = p.offset + p.width() as u32;
        match out.iter_mut().find(|b| b.0 == block) {
            Some(b) => {
                b.1 = b.1.min(p.offset);
                b.2 = b.2.max(end);
            }
            None => out.push((block, p.offset, end)),
        }
    }
    out.into_iter().map(|(_, s, e)| (s, e - s)).collect()
}

pub fn checksum(body: &[u8]) -> u8 {
    let s: u32 = body.iter().map(|&b| b as u32).sum();
    ((128 - (s % 128)) % 128) as u8
}

fn build(device: u8, cmd: u8, body: &[u8]) -> Vec<u8> {
    let mut m = vec![0xF0, 0x41, device];
    m.extend_from_slice(&MODEL);
    m.push(cmd);
    m.extend_from_slice(body);
    m.push(checksum(body));
    m.push(0xF7);
    m
}

pub fn dt1(addr7: u32, data: &[u8], device: u8) -> Vec<u8> {
    let mut body = addr7.to_be_bytes().to_vec();
    body.extend_from_slice(data);
    build(device, DT1, &body)
}

pub fn rq1(addr7: u32, size: u32, device: u8) -> Vec<u8> {
    let mut body = addr7.to_be_bytes().to_vec();
    body.extend_from_slice(&to_addr7(size).to_be_bytes());
    build(device, RQ1, &body)
}

pub fn editor_mode(on: bool, device: u8) -> Vec<u8> {
    dt1(CMD_EDITOR_MODE, &[on as u8], device)
}

pub fn select_rig(rig: usize, device: u8) -> Vec<u8> {
    dt1(CMD_RIG_SELECT, &[0, rig as u8], device)
}

pub fn write_rig(rig: usize, device: u8) -> Vec<u8> {
    dt1(CMD_RIG_WRITE, &[0, rig as u8], device)
}

pub fn set_value(p: &ParamDef, value: i32, rig: Option<usize>, device: u8) -> Vec<u8> {
    dt1(to_addr7(p.address(rig)), &p.encode(value), device)
}

pub fn is_identity_reply(m: &[u8]) -> bool {
    m.len() >= 15 && m[0] == 0xF0 && m[1] == 0x7E && m[3] == 0x06 && m[4] == 0x02 && m[5] == 0x41 && m[6] == MODEL[3]
}

/// (linear address, data) of a valid DT1 from this model.
pub fn parse_dt1(m: &[u8]) -> Option<(u32, Vec<u8>)> {
    if m.len() < 15 || m[0] != 0xF0 || m[1] != 0x41 || *m.last()? != 0xF7 || m[3..7] != MODEL || m[7] != DT1 {
        return None;
    }
    let body = &m[8..m.len() - 2];
    if body.len() < 5 || checksum(body) != m[m.len() - 2] {
        return None;
    }
    let addr = u32::from_be_bytes([body[0], body[1], body[2], body[3]]);
    Some((to_linear(addr), body[4..].to_vec()))
}

/// (linear address, size) of a valid RQ1 (used by the simulated unit).
pub fn parse_rq1(m: &[u8]) -> Option<(u32, u32)> {
    if m.len() != 18 || m[0] != 0xF0 || m[1] != 0x41 || m[3..7] != MODEL || m[7] != RQ1 {
        return None;
    }
    let body = &m[8..16];
    if checksum(body) != m[16] {
        return None;
    }
    let a = u32::from_be_bytes([body[0], body[1], body[2], body[3]]);
    let n = u32::from_be_bytes([body[4], body[5], body[6], body[7]]);
    Some((to_linear(a), to_linear(n)))
}
