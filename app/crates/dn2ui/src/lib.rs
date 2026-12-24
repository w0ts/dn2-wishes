// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The Digitone II editor's screens, shared by the app (crates/dn2app: a window of its own) and the plugin
//! (crates/dn2plug: a window inside the host). Nothing here opens a window: `app::App::ui` draws into the `egui::Ui`
//! it is given. What differs between the two is in `host`.

pub mod algo;
pub mod app;
pub mod comproute_ui;
pub mod engines;
pub mod format;
mod fx_handles;
#[cfg(feature = "cli")]
pub mod headless;
pub mod history;
pub mod host;
pub mod icons;
pub mod input_view;
pub mod inserts;
pub mod pixicons;
#[cfg(feature = "cli")]
pub mod keeper_cli;
pub mod keynotes;
pub mod knob;
pub mod lamps_poll;
#[cfg(feature = "launchpad")]
pub mod launchpads;
pub mod learn;
pub mod link;
pub mod livectl;
#[cfg(feature = "cli")]
pub mod machine_cli;
pub mod machine_ui;
pub mod matrix;
pub mod matrix_ui;
pub mod route_table;
pub mod meter;
pub mod midi;
pub mod mixer;
pub mod model;
pub mod pack;
pub mod monitor;
pub mod pages;
pub mod play_live;
pub mod kit_confirm;
pub mod kit_ui;
#[cfg(feature = "cli")]
pub mod preset_cli;
pub mod preset_save_ui;
pub mod preset_io;
pub mod preset_live;
pub mod preset_ui;
#[cfg(feature = "cli")]
pub mod probe;
#[cfg(feature = "cli")]
pub mod recall_cli;
mod record;
#[cfg(any(feature = "cli", test))]
pub mod render;
pub mod restore;
pub mod graph_edit;
pub mod screen;
pub mod screen_graphs;
pub mod sendfx;
mod sent;
pub mod settings;
pub mod shape_edit;
pub mod settings_ui;
pub mod snapshots;
pub mod status_bar;
pub mod strip_ctl;
pub mod strips;
pub mod theme;
pub mod undo;
pub mod view;
#[cfg(feature = "cli")]
pub mod wedit_cli;
pub mod wedit_io;
pub mod wedit_ui;
pub mod widgets;
pub mod winstate;
#[cfg(feature = "cli")]
pub mod wishes_cli;
pub mod wpages;
pub mod wpoll;
