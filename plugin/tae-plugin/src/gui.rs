//! The plugin window: status and rig on top, the main settings below.

use crate::{Shared, P};
use nih_plug::prelude::*;
use nih_plug_egui::egui::{self, Color32, RichText, Vec2};
use nih_plug_egui::widgets::ParamSlider;
use nih_plug_egui::{create_egui_editor, EguiState};
use std::sync::Arc;
use tae_core::controls::{Control, Look, CONTROLS};
use tae_core::{Cmd, Snapshot, State};

pub const WIDTH: u32 = 980;
pub const HEIGHT: u32 = 600;

const BG: Color32 = Color32::from_rgb(0x1f, 0x23, 0x26);
const CARD: Color32 = Color32::from_rgb(0x2b, 0x30, 0x35);
const CELL: Color32 = Color32::from_rgb(0x3a, 0x40, 0x47);
const GOLD: Color32 = Color32::from_rgb(0xf0, 0xb4, 0x29);
const GREEN: Color32 = Color32::from_rgb(0x34, 0xc7, 0x6a);
const RED: Color32 = Color32::from_rgb(0xe0, 0x3e, 0x36);
const DIM: Color32 = Color32::from_rgb(0x8a, 0x8f, 0x9a);

#[derive(Default)]
struct Ui {
    seen_generation: u64,
    follow: bool,
    write_open: bool,
    write_slot: usize,
    write_name: String,
    confirm: bool,
}

pub fn create(sh: Arc<Shared>, state: Arc<EguiState>) -> Option<Box<dyn Editor>> {
    create_egui_editor(
        state,
        Ui { follow: true, ..Default::default() },
        |ctx, _| style(ctx),
        move |ctx, setter, st| {
            ctx.request_repaint_after(std::time::Duration::from_millis(100));
            let snap = sh.tae.snapshot();
            if st.follow && snap.generation != st.seen_generation && snap.state == State::Ready {
                st.seen_generation = snap.generation;
                follow_unit(&sh, setter, &snap);
            }
            egui::TopBottomPanel::top("top").frame(frame(BG)).show(ctx, |ui| top(ui, &sh, setter, st, &snap));
            egui::TopBottomPanel::bottom("foot").frame(frame(BG)).show(ctx, |ui| {
                ui.horizontal(|ui| {
                    ui.checkbox(&mut st.follow, "Follow the unit")
                        .on_hover_text("When a rig is loaded on the unit, show its settings here");
                    ui.label(RichText::new(
                        "Changes play straight away. Write stores them in a rig slot. \
                         Audio passes through unchanged: the Tube Amp Expander makes the sound.",
                    ).color(DIM).small());
                });
            });
            egui::CentralPanel::default().frame(frame(BG)).show(ctx, |ui| {
                ui.add_enabled_ui(snap.state == State::Ready, |ui| body(ui, &sh, setter, &snap));
            });
            if st.write_open {
                write_window(ctx, &sh, st, &snap);
            }
        },
    )
}

fn style(ctx: &egui::Context) {
    let mut s = (*ctx.style()).clone();
    s.visuals = egui::Visuals::dark();
    s.visuals.panel_fill = BG;
    s.visuals.selection.bg_fill = GOLD.gamma_multiply(0.7);
    s.visuals.widgets.inactive.bg_fill = CELL;
    s.visuals.widgets.inactive.weak_bg_fill = CELL;
    s.spacing.item_spacing = Vec2::new(6.0, 5.0);
    s.spacing.slider_width = 120.0;
    ctx.set_style(s);
}

fn frame(fill: Color32) -> egui::Frame {
    egui::Frame::new().fill(fill).inner_margin(egui::Margin::same(8))
}

fn set_param(setter: &ParamSetter, p: &P, v: i32) {
    match p {
        P::Bool(b) => {
            setter.begin_set_parameter(b);
            setter.set_parameter(b, v != 0);
            setter.end_set_parameter(b);
        }
        P::Int(i) => {
            setter.begin_set_parameter(i);
            setter.set_parameter(i, v);
            setter.end_set_parameter(i);
        }
    }
}

/// Copy the unit's settings into the plugin's parameters.
fn follow_unit(sh: &Shared, setter: &ParamSetter, snap: &Snapshot) {
    let p = &sh.params;
    if let Some(r) = snap.current_rig {
        if p.rig.value() != r as i32 + 1 {
            setter.begin_set_parameter(&p.rig);
            setter.set_parameter(&p.rig, r as i32 + 1);
            setter.end_set_parameter(&p.rig);
        }
    }
    for (c, prm) in CONTROLS.iter().zip(&p.controls) {
        if let Some(&v) = snap.values.get(c.param) {
            if prm.value() != v {
                set_param(setter, prm, v);
            }
        }
    }
}

fn top(ui: &mut egui::Ui, sh: &Shared, setter: &ParamSetter, st: &mut Ui, snap: &Snapshot) {
    ui.horizontal(|ui| {
        ui.label(RichText::new("Ouroboros TAE Control").size(20.0).strong().color(GOLD));
        let col = match snap.state {
            State::Ready => GREEN,
            State::Connecting => GOLD,
            State::Failed => RED,
            State::Offline => DIM,
        };
        let (r, _) = ui.allocate_exact_size(Vec2::splat(12.0), egui::Sense::hover());
        ui.painter().circle_filled(r.center(), 5.0, col);
        ui.label(RichText::new(&snap.message).color(DIM));
        ui.with_layout(egui::Layout::right_to_left(egui::Align::Center), |ui| {
            if ui.button("Reconnect").clicked() {
                sh.tae.send(Cmd::Reconnect);
            }
        });
    });
    ui.add_space(4.0);
    ui.add_enabled_ui(snap.state == State::Ready, |ui| {
        ui.horizontal(|ui| {
            ui.label("Rig:");
            let p = &sh.params.rig;
            let cur = p.value();
            let label = |r: i32| {
                let n = snap.rig_names.get((r - 1) as usize).cloned().unwrap_or_default();
                if n.is_empty() { format!("{r}") } else { format!("{r}: {n}") }
            };
            egui::ComboBox::from_id_salt("rig").width(220.0).selected_text(label(cur)).show_ui(ui, |ui| {
                for r in 1..=10 {
                    if ui.selectable_label(r == cur, label(r)).clicked() && r != cur {
                        setter.begin_set_parameter(p);
                        setter.set_parameter(p, r);
                        setter.end_set_parameter(p);
                    }
                }
            });
            if ui.button("Get settings from the unit").on_hover_text("Read the rig being played and show it here").clicked() {
                sh.tae.send(Cmd::ReadRig);
                st.seen_generation = 0;
                st.follow = true;
            }
            if ui.button("Write…").on_hover_text("Store these settings in a rig slot on the unit").clicked() {
                st.write_open = true;
                st.confirm = false;
                st.write_slot = snap.current_rig.unwrap_or(0);
                st.write_name = snap.rig_names.get(st.write_slot).cloned().unwrap_or_default();
            }
        });
    });
}

fn body(ui: &mut egui::Ui, sh: &Shared, setter: &ParamSetter, snap: &Snapshot) {
    let w = (ui.available_width() - 2.0 * ui.spacing().item_spacing.x) / 3.0;
    ui.horizontal_top(|ui| {
        let cols: [&[&str]; 3] = [&["Cab & Mic"], &["Compressor", "Delay"], &["Reverb", "Output"]];
        for secs in cols {
            ui.vertical(|ui| {
                ui.set_width(w);
                for s in secs {
                    section(ui, s, sh, setter, snap, w);
                    ui.add_space(6.0);
                }
            });
        }
    });
}

fn section(ui: &mut egui::Ui, name: &str, sh: &Shared, setter: &ParamSetter, snap: &Snapshot, w: f32) {
    egui::Frame::new().fill(CARD).corner_radius(6).inner_margin(egui::Margin::same(8)).show(ui, |ui| {
        ui.set_width(w - 16.0);
        ui.label(RichText::new(name).strong());
        egui::Grid::new(name).num_columns(2).spacing([8.0, 4.0]).show(ui, |ui| {
            for (c, p) in CONTROLS.iter().zip(&sh.params.controls).filter(|(c, _)| c.section == name) {
                ui.label(c.label);
                control(ui, c, p, setter, snap, (w - 185.0).max(110.0));
                ui.end_row();
            }
        });
    });
}

fn control(ui: &mut egui::Ui, c: &'static Control, p: &P, setter: &ParamSetter, snap: &Snapshot, cw: f32) {
    match (c.look, p) {
        (Look::Switch, P::Bool(b)) => {
            let on = b.value();
            let btn = egui::Button::new(RichText::new(if on { "On" } else { "Off" })
                .color(if on { Color32::BLACK } else { Color32::LIGHT_GRAY }))
                .fill(if on { GOLD } else { CELL })
                .min_size(Vec2::new(64.0, 0.0));
            if ui.add(btn).clicked() {
                setter.begin_set_parameter(b);
                setter.set_parameter(b, !on);
                setter.end_set_parameter(b);
            }
        }
        (Look::Choice(..), P::Int(i)) => {
            let cur = i.value();
            let ir = c.param.starts_with("sim.user_ir_") && c.param.ends_with("_type");
            let label = |v: i32| {
                let base = c.show(v);
                match snap.ir_names.get(v as usize).filter(|n| ir && !n.is_empty()) {
                    Some(n) => format!("{base}: {n}"),
                    None => base,
                }
            };
            egui::ComboBox::from_id_salt(c.key).width(cw).selected_text(label(cur)).show_ui(ui, |ui| {
                for (v, _) in c.choices() {
                    if ui.selectable_label(v == cur, label(v)).clicked() {
                        setter.begin_set_parameter(i);
                        setter.set_parameter(i, v);
                        setter.end_set_parameter(i);
                    }
                }
            });
        }
        (_, P::Int(i)) => {
            ui.add(ParamSlider::for_param(i, setter).with_width(cw - 4.0));
        }
        _ => {
            ui.label("?");
        }
    }
}

fn write_window(ctx: &egui::Context, sh: &Shared, st: &mut Ui, snap: &Snapshot) {
    let mut open = true;
    egui::Window::new("Write rig").collapsible(false).resizable(false).open(&mut open).show(ctx, |ui| {
        ui.horizontal(|ui| {
            ui.label("Store in:");
            let name = |r: usize| format!("{}: {}", r + 1, snap.rig_names.get(r).cloned().unwrap_or_default());
            egui::ComboBox::from_id_salt("slot").selected_text(name(st.write_slot)).show_ui(ui, |ui| {
                for r in 0..10 {
                    ui.selectable_value(&mut st.write_slot, r, name(r));
                }
            });
        });
        ui.horizontal(|ui| {
            ui.label("Name:");
            ui.add(egui::TextEdit::singleline(&mut st.write_name).char_limit(16).desired_width(180.0));
        });
        let replacing = Some(st.write_slot) != snap.current_rig;
        if replacing && !st.confirm {
            ui.label(RichText::new(format!("This replaces rig {} on the unit.", st.write_slot + 1)).color(GOLD));
        }
        ui.horizontal(|ui| {
            let label = if replacing && !st.confirm { "Replace…" } else { "Write" };
            if ui.button(label).clicked() {
                if replacing && !st.confirm {
                    st.confirm = true;
                } else {
                    let name = if st.write_name.trim().is_empty() { "INIT RIG".into() } else { st.write_name.clone() };
                    sh.tae.send(Cmd::WriteRig(st.write_slot, name));
                    st.write_open = false;
                }
            }
            if ui.button("Cancel").clicked() {
                st.write_open = false;
            }
        });
    });
    if !open {
        st.write_open = false;
    }
}
