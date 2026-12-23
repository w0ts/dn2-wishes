//! The plugin's window, drawn offscreen on a recorded kit: no host, no DN2, no USB, no MIDI.
//! The pictures stay in `target/window/` to look at.

use dn2plug::editor::Side;
use dn2plug::window::SIZE;
use dn2plug::Dn2Plug;
use dn2ui::app::App;
use dn2ui::host::{Host, Kept};
use dn2ui::settings::Settings;
use dn2ui::view::Sel;
use egui_kittest::kittest::Queryable;
use egui_kittest::Harness;
use nice_plug::context::gui::{GuiContext, GuiContextInner};
use nice_plug::context::PluginApi;
use nice_plug::params::persist::PersistentField;
use nice_plug::prelude::{ParamPtr, PluginState};
use std::sync::Arc;

struct NoHost;

impl GuiContextInner for NoHost {
    fn plugin_api(&self) -> PluginApi {
        PluginApi::Clap
    }
    unsafe fn raw_begin_set_parameter(&self, _param: ParamPtr) {}
    unsafe fn raw_set_parameter_normalized(&self, _param: ParamPtr, _normalized: f32) {}
    unsafe fn raw_end_set_parameter(&self, _param: ParamPtr) {}
    fn get_state(&self) -> PluginState {
        unreachable!("the window never asks for the state")
    }
    fn set_state(&self, _state: PluginState) {}
    fn request_restart(&self) {}
}

fn picture(h: &mut Harness<'_, Option<App>>, name: &str) {
    let dir = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("target/window");
    std::fs::create_dir_all(&dir).unwrap();
    h.render().unwrap().save(dir.join(name)).unwrap();
}

#[test]
fn the_window_is_the_app_with_the_plugins_page_and_question() {
    let p = Dn2Plug::default();
    let side = Side { params: p.params_arc(), status: p.status(), strips: p.strips(), gui: GuiContext::new(Arc::new(NoHost)) };
    p.strips().set(Kept { view: Sel::Track(1), ..Kept::default() });
    let kit = obclient::Kit::parse(include_bytes!("../../../testdata/kit_probe.raw")).unwrap();
    let mut made = Some((kit, side));
    let mut h = Harness::builder().with_size(egui::Vec2::new(SIZE.0, SIZE.1)).wgpu().with_context_setup(dn2ui::theme::apply).build_ui_state(
        move |ui, app: &mut Option<App>| {
            if let Some((kit, side)) = made.take() {
                *app = Some(App::offline(ui.ctx().clone(), kit, Settings::default(), Host::Plugin(Box::new(side))));
            }
            app.as_mut().unwrap().ui(ui);
        },
        None,
    );
    h.run_steps(3);
    picture(&mut h, "1-track.png");
    h.get_by_label("PLUGIN").click();
    h.run_steps(3);
    h.get_by_label("REVERB");
    picture(&mut h, "2-plugin-page.png");
    h.get_by_label("PLUGIN").click();
    h.run_steps(3);
    // a song that is opened with another project than the DN2's, after NO
    let song = &p.params_arc().song;
    song.set("0000000000000001 AAAA".into());
    song.0.ask();
    h.run_steps(3);
    picture(&mut h, "3-question.png");
    h.get_by_label("NO").click();
    h.run_steps(3);
    h.get_by_label("Load the song's project into the DN2");
    // a drag on a knob, the arrow in the title bar, and back: the history is kept by the plugin, not by the window
    let history = || {
        let past = p.strips().past.lock().unwrap().history.next_undo().map(|s| s.label.clone());
        past
    };
    assert_eq!(history(), None);
    let mut at = egui::Pos2::new(SIZE.0 * 0.5, 0.0);
    let button = |pressed: bool, pos: egui::Pos2| egui::Event::PointerButton { pos, button: egui::PointerButton::Primary, pressed, modifiers: egui::Modifiers::NONE };
    // the first knob found down the middle of the window, below the strips
    while history().is_none() {
        at.y += 14.0;
        assert!(at.y < SIZE.1, "no knob under x {}", at.x);
        if at.y < 420.0 {
            continue;
        }
        h.event(egui::Event::PointerMoved(at));
        h.step();
        h.event(button(true, at));
        h.step();
        for k in 1..6 {
            h.event(egui::Event::PointerMoved(at - egui::Vec2::new(0.0, 8.0 * k as f32)));
            h.step();
        }
        h.event(button(false, at));
        h.run_steps(2);
    }
    println!("turned: {:?} at {at:?}", history());
    picture(&mut h, "4-undo.png");
    h.get_by_label("Undo").click();
    h.run_steps(8);
    assert_eq!(history(), None, "one drag is one step");
    picture(&mut h, "5-undone.png");
    h.get_by_label("Redo").click();
    h.run_steps(8);
    assert!(history().is_some());
}
