//! The app's own window: dn2ui's screens under eframe, the saved size and place, the icon.

use dn2ui::app::App;
use dn2ui::{theme, winstate};
use eframe::egui;

/// The first window's inner size, where the screen has the room.
const SIZE: (f32, f32) = (1280.0, 1000.0);

struct Window(App);

impl eframe::App for Window {
    /// Called on shutdown (and now and then): the settings are written once more.
    fn save(&mut self, _storage: &mut dyn eframe::Storage) {
        self.0.save_now();
    }

    fn ui(&mut self, ui: &mut egui::Ui, _frame: &mut eframe::Frame) {
        self.0.ui(ui);
    }
}

pub fn run() -> eframe::Result {
    let saved = dn2ui::app::load_settings();
    let mut viewport = egui::ViewportBuilder::default().with_inner_size([SIZE.0, SIZE.1]).with_min_inner_size([winstate::MIN_SIZE.0, winstate::MIN_SIZE.1]).with_title("Wishes")
        // macOS: one bar (the User, 2026-12-17): the app's bar is the title bar, under the window buttons
        .with_fullsize_content_view(true)
        .with_titlebar_shown(false)
        .with_title_shown(false);
    // the app's icon in Wishes' colours (dn2ui/assets/icon.svg, rendered with rsvg-convert): the Dock and the app switcher
    match eframe::icon_data::from_png_bytes(include_bytes!("../../dn2ui/assets/icon-512.png")) {
        Ok(icon) => viewport = viewport.with_icon(std::sync::Arc::new(icon)),
        Err(e) => eprintln!("icon: not loaded ({e}); the default icon stays"),
    }
    // the saved window, put back onto a screen that exists now; the first time one that fits the main screen
    let screens = winstate::screens();
    if let Some(g) = saved.window.map(|g| g.clamped(&screens)).or_else(|| winstate::first_window(SIZE, &screens)) {
        viewport = viewport.with_inner_size([g.w, g.h]).with_position([g.x, g.y]);
    }
    let opts = eframe::NativeOptions { viewport, ..Default::default() };
    eframe::run_native(
        "Wishes",
        opts,
        Box::new(|cc| {
            theme::apply(&cc.egui_ctx);
            Ok(Box::new(Window(App::new(cc.egui_ctx.clone(), saved, dn2ui::host::Host::Window))))
        }),
    )
}
