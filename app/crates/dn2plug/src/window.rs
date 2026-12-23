//! The plugin's window: the app's whole editor (crates/dn2ui) inside the host.
//!
//! The editor exists only while the window is open: it talks to the DN2 (a dn2d client of its own, the USB MIDI port),
//! which a closed window must not do. The toolkit does not say when its window closes, so the link's thread looks
//! (`Window::sweep`) and drops the editor there.

use crate::editor::Side;
use crate::kept::Strips;
use crate::link::LinkConfig;
use crate::status::Status;
use crate::Dn2Params;
use dn2ui::app::App;
use dn2ui::host::Host;
use nice_plug::context::gui::GuiContext;
use nice_plug::editor::dpi::LogicalSize;
use nice_plug::editor::SizeConstraints;
use nice_plug::prelude::ResizeHint;
use nice_plug_egui::baseview::HandlerError;
use nice_plug_egui::{create_egui_editor, Code, EguiEditor, EguiEditorState, EguiNiceSettings, Frame, KeyCapture, NiceEguiApp, RepaintNotifier};
use std::sync::{Arc, Mutex, MutexGuard};
use std::time::{Duration, Instant};

pub const SIZE: (f32, f32) = (1280.0, 860.0);
/// The window may be reported closed for a moment while it is being opened.
const CLOSED_FOR: Duration = Duration::from_secs(1);

pub struct Window {
    state: Arc<EguiEditorState>,
    /// The editor, and since when its window has been closed.
    app: Mutex<(Option<App>, Option<Instant>)>,
}

impl Default for Window {
    fn default() -> Window {
        Window { state: EguiEditorState::from_size(LogicalSize::new(SIZE.0, SIZE.1), 1.0), app: Mutex::new((None, None)) }
    }
}

impl Window {
    fn lock(&self) -> MutexGuard<'_, (Option<App>, Option<Instant>)> {
        self.app.lock().unwrap_or_else(|p| p.into_inner())
    }

    /// The link's thread, now and then: let go of the editor of a closed window.
    pub fn sweep(&self, now: Instant) {
        if self.state.is_open() {
            return;
        }
        let gone = {
            let mut g = self.lock();
            if g.0.is_none() {
                return;
            }
            let since = *g.1.get_or_insert(now);
            if now.saturating_duration_since(since) < CLOSED_FOR {
                return;
            }
            g.0.take()
        };
        drop(gone); // ends its threads, outside the lock
    }
}

/// 1-8 and Q-I select tracks, 9 / 0 / - INPUT, the send FX and MASTER, P the preset window
/// (`dn2ui::view::sel_for_key`); Z-M, S-J and comma / period play the DN2's active track (`dn2ui::keynotes`; space stays
/// the host's).
const TRACK_KEYS: [Code; 34] = [
    Code::Digit1,
    Code::Digit2,
    Code::Digit3,
    Code::Digit4,
    Code::Digit5,
    Code::Digit6,
    Code::Digit7,
    Code::Digit8,
    Code::Digit9,
    Code::Digit0,
    Code::Minus,
    Code::KeyQ,
    Code::KeyW,
    Code::KeyE,
    Code::KeyR,
    Code::KeyT,
    Code::KeyY,
    Code::KeyU,
    Code::KeyI,
    Code::KeyP,
    Code::KeyZ,
    Code::KeyS,
    Code::KeyX,
    Code::KeyD,
    Code::KeyC,
    Code::KeyV,
    Code::KeyG,
    Code::KeyB,
    Code::KeyH,
    Code::KeyN,
    Code::KeyJ,
    Code::KeyM,
    Code::Comma,
    Code::Period,
];

pub struct Screens {
    window: Arc<Window>,
    params: Arc<Dn2Params>,
    status: Arc<Status>,
    strips: Arc<Strips>,
}

impl NiceEguiApp for Screens {
    fn build(&mut self, ctx: egui::Context, gui: GuiContext, _frame: &mut Frame) -> Result<(), HandlerError> {
        dn2ui::theme::apply(&ctx);
        let cfg = LinkConfig::from_env();
        dn2ui::link::set_dn2d(cfg.dir, cfg.spawn);
        let side = Side { params: self.params.clone(), status: self.status.clone(), strips: self.strips.clone(), gui };
        let app = App::new(ctx, dn2ui::app::load_settings(), Host::Plugin(Box::new(side)));
        let old = std::mem::replace(&mut *self.window.lock(), (Some(app), None));
        drop(old);
        Ok(())
    }

    fn ui(&mut self, ui: &mut egui::Ui, frame: &mut Frame) {
        // the host keeps its keys (space, its shortcuts) except the track keys; a text field takes all
        let all = ui.ctx().egui_wants_keyboard_input();
        frame.set_key_capture(if all { KeyCapture::CaptureAll } else { KeyCapture::CaptureCodes(TRACK_KEYS.to_vec()) });
        let mut g = self.window.lock();
        g.1 = None;
        if let Some(app) = &mut g.0 {
            app.ui(ui);
        }
    }
}

pub fn create(window: Arc<Window>, params: Arc<Dn2Params>, status: Arc<Status>, strips: Arc<Strips>) -> Option<EguiEditor<Screens>> {
    let (w, h) = dn2ui::winstate::MIN_SIZE;
    let resize = ResizeHint { size_constraints: SizeConstraints::min_logical_size(LogicalSize::new(w, h)), ..ResizeHint::RESIZABLE };
    let settings = EguiNiceSettings::new().with_tile("Wishes").with_resize_hint(resize);
    create_egui_editor(window.state.clone(), RepaintNotifier::new(), settings, Screens { window, params, status, strips })
}
