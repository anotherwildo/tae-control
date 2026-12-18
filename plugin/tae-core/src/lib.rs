//! TAE Control's core in Rust: the BOSS WAZA Tube Amp Expander's editor
//! protocol, a session that talks to the unit, and a `Controller` that keeps
//! it connected on its own thread. Used by the TAE Control CLAP/VST3 plugin and
//! by Ouroboros Studio's TAE pedal.

pub mod controls;
pub mod link;
pub mod params;
pub mod pedal;
pub mod protocol;
pub mod session;

pub use pedal::{Cmd, Controller, Scene, Snapshot};
pub use session::State;

#[cfg(test)]
mod tests;
