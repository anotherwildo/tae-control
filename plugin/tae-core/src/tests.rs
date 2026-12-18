use crate::controls::CONTROLS;
use crate::pedal::{Cmd, Controller, Scene};
use crate::protocol::{self as pr};
use crate::session::{Done, Event, FakeUnit, Session, State};
use crate::{params, State as S};
use std::time::{Duration, Instant};

fn pump(s: &mut Session, u: &mut FakeUnit) -> Vec<Event> {
    let mut evs = vec![];
    let start = Instant::now();
    let mut now = start;
    loop {
        for m in s.take_outgoing() {
            u.receive(&m);
        }
        for m in u.outbox.drain(..).collect::<Vec<_>>() {
            s.feed(&m, now);
        }
        now += Duration::from_millis(25);
        s.tick(now);
        evs.extend(s.take_events());
        if !s.busy() && s.take_outgoing().is_empty() {
            return evs;
        }
        assert!(now - start < Duration::from_secs(60), "stuck");
    }
}

#[test]
fn address_math() {
    for a in [0x1000_0000u32, 0x1001_7F7F, 0x605F_0000, 0x7F00_0104] {
        assert_eq!(pr::to_addr7(pr::to_linear(a)), a);
    }
    assert_eq!(pr::rig_base(Some(0)), pr::to_linear(0x1001_0000));
    assert_eq!(pr::ir_slot_base(31), pr::to_linear(0x605F_0000));
}

#[test]
fn messages_match_python_app() {
    // Same bytes as taecontrol.protocol.editor_mode(True) and rq1(0x10000000, 300).
    assert_eq!(pr::editor_mode(true, 0x10), vec![0xF0, 0x41, 0x10, 0, 0, 0, 0x59, 0x12, 0x7F, 0, 0, 1, 1, 0x7F, 0xF7]);
    let m = pr::rq1(0x1000_0000, 300, 0x10);
    assert_eq!(&m[12..16], &[0, 0, 2, 44]);
    assert_eq!(pr::parse_rq1(&m), Some((pr::to_linear(0x1000_0000), 300)));
}

#[test]
fn encode_decode() {
    let t = pr::rig_param("delay.time");
    assert_eq!(t.encode(400), vec![0, 1, 9, 0]);
    for v in [1, 1999, 2018] {
        assert_eq!(t.decode(&t.encode(v)), v);
    }
    let tone = pr::rig_param("rev.tone");
    assert_eq!(tone.decode(&tone.encode(-37)), -37);
    assert_eq!(pr::system_param("midi.device_id").encode(17), vec![0x10]);
    let name = pr::rig_param("com.name");
    assert_eq!(name.decode_text(&name.encode_text("HELLO")), "HELLO");
    assert_eq!(params::RIG.len(), 164);
    assert_eq!(params::SYSTEM.len(), 184);
}

#[test]
fn every_control_maps_to_a_real_param() {
    for c in CONTROLS {
        let p = c.def();
        let vals: Vec<i32> = c.choices().iter().map(|x| x.0).collect();
        if !vals.is_empty() {
            assert_eq!(*vals.iter().min().unwrap(), p.lo, "{}", c.key);
            assert_eq!(*vals.iter().max().unwrap(), p.hi, "{}", c.key);
        }
    }
}

#[test]
fn session_connect_edit_select_write() {
    let mut u = FakeUnit::new();
    let mut s = Session::new();
    s.connect(Instant::now());
    let evs = pump(&mut s, &mut u);
    assert_eq!(s.state, State::Ready);
    assert!(u.editor_mode);
    assert!(evs.contains(&Event::Done(Done::Connected)));
    assert_eq!(s.rig_names[0], "CLEAN PLEXI");
    assert_eq!(s.version, "3.00 (build 040)");
    s.select_rig(4, Instant::now());
    pump(&mut s, &mut u);
    assert_eq!(s.text(pr::rig_param("com.name"), None).unwrap(), "AMBIENT");
    assert_eq!(s.current_rig(), Some(4));
    s.set(pr::rig_param("delay.time"), 1234, None, Instant::now());
    s.write_rig(8, "MY RIG", Instant::now());
    let evs = pump(&mut s, &mut u);
    assert!(evs.contains(&Event::Done(Done::Written(8))));
    assert_eq!(s.rig_names[8], "MY RIG");
    let p = pr::rig_param("delay.time");
    let a = p.address(Some(8));
    let raw: Vec<u8> = (0..4).map(|i| u.mem[&(a + i)]).collect();
    assert_eq!(p.decode(&raw), 1234);
    s.disconnect(Instant::now());
    for m in s.take_outgoing() {
        u.receive(&m);
    }
    assert!(!u.editor_mode);
}

#[test]
fn session_times_out() {
    let mut s = Session::new();
    let t = Instant::now();
    s.connect(t);
    s.take_outgoing();
    s.tick(t + Duration::from_secs(4));
    assert_eq!(s.state, State::Failed);
}

#[test]
fn controller_with_demo_unit() {
    let c = Controller::start_demo();
    let wait = |c: &Controller, f: &dyn Fn(&crate::Snapshot) -> bool| {
        let t = Instant::now();
        while !f(&c.snapshot()) {
            assert!(t.elapsed() < Duration::from_secs(20), "timed out: {:?}", c.snapshot().message);
            std::thread::sleep(Duration::from_millis(10));
        }
    };
    wait(&c, &|s| s.state == S::Ready && s.generation > 0);
    assert_eq!(c.snapshot().rig_names[2], "HIGH GAIN");
    let g = c.snapshot().generation;
    c.send(Cmd::SelectRig(2));
    wait(&c, &|s| s.generation > g);
    assert_eq!(c.snapshot().current_rig, Some(2));
    assert_eq!(c.snapshot().values["sim.preset_cab_type"], 4);
    c.send(Cmd::Set("delay.time", 777));
    c.send(Cmd::ReadRig);
    wait(&c, &|s| s.values.get("delay.time") == Some(&777));
    let mut sc = Scene { rig: Some(5), ..Default::default() };
    sc.values.insert("rev.sw".into(), 0);
    let g = c.snapshot().generation;
    c.send(Cmd::Scene(sc));
    wait(&c, &|s| s.generation > g && s.current_rig == Some(5));
}

#[test]
fn set_value_matches_python() {
    // taecontrol.protocol.set_param(RIG["delay.time"], 400, rig=3)
    let m = pr::set_value(pr::rig_param("delay.time"), 400, Some(3), 0x10);
    assert_eq!(m, vec![240, 65, 16, 0, 0, 0, 89, 18, 16, 4, 8, 3, 0, 1, 9, 0, 87, 247]);
    assert_eq!(pr::IDENTITY_REQUEST.to_vec(), vec![0xF0, 0x7E, 0x7F, 0x06, 0x01, 0xF7]);
}

#[test]
fn show_and_parse_round_trip() {
    for c in CONTROLS {
        let d = c.def();
        for v in d.lo..=d.hi {
            assert_eq!(c.parse(&c.show(v)), Some(v), "{} {v} -> {}", c.key, c.show(v));
        }
    }
}
