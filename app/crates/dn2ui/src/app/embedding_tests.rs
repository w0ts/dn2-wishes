// SPDX-License-Identifier: AGPL-3.0-or-later OR GPL-3.0-or-later
//! The editor inside another app's panel (`Host::Embedded`): the context keeps that app's look, fonts and keys; the
//! app's own window keeps ours.

use super::*;
use crate::host::{EmbedSide, Host};
use crate::settings::Settings;
use egui::{pos2, vec2, Context, Event, FontData, FontDefinitions, FontFamily, Key, Modifiers, RawInput, Rect, Style, ThemePreference, UiBuilder};

const RAW: &[u8] = include_bytes!("../../../../testdata/kit_probe.raw");
/// The embedding app's screen; the editor is drawn in its right part only.
const SCREEN: Rect = Rect { min: pos2(0.0, 0.0), max: pos2(1600.0, 900.0) };
const EDITOR: Rect = Rect { min: pos2(400.0, 50.0), max: pos2(1600.0, 900.0) };

/// An app with no DN2 audio of its own: every default.
struct NoAudio;
impl EmbedSide for NoAudio {}

fn kit() -> obclient::Kit {
    obclient::Kit::parse(RAW).unwrap()
}

/// What the embedding app set up: its own font family next to egui's, light, its own spacing.
fn host_ctx() -> Context {
    let ctx = Context::default();
    let mut fonts = FontDefinitions::default();
    let first = fonts.families[&FontFamily::Proportional][0].clone();
    let data: FontData = (*fonts.font_data[&first]).clone();
    fonts.font_data.insert("host-font".into(), std::sync::Arc::new(data));
    fonts.families.get_mut(&FontFamily::Proportional).unwrap().insert(0, "host-font".into());
    fonts.families.insert(FontFamily::Name("Host".into()), vec!["host-font".into()]);
    ctx.set_fonts(fonts);
    ctx.set_theme(ThemePreference::Light);
    ctx.all_styles_mut(|s| s.spacing.item_spacing = vec2(3.0, 1.0));
    // the app's own first frame (its theme goes to its window here), before any editor
    ctx.run_ui(RawInput { screen_rect: Some(SCREEN), ..Default::default() }, |_| {}).textures_delta.clear();
    ctx
}

struct Global {
    dark: Style,
    light: Style,
    current: Style,
    theme: ThemePreference,
    fonts: FontDefinitions,
}

fn global(ctx: &Context) -> Global {
    Global {
        dark: (*ctx.style_of(egui::Theme::Dark)).clone(),
        light: (*ctx.style_of(egui::Theme::Light)).clone(),
        current: (*ctx.global_style()).clone(),
        theme: ctx.options(|o| o.theme_preference),
        fonts: ctx.fonts(|f| f.definitions().clone()),
    }
}

fn assert_same(a: &Global, b: &Global) {
    assert!(a.dark == b.dark, "the dark style changed");
    assert!(a.light == b.light, "the light style changed");
    assert!(a.current == b.current, "the current style changed");
    assert_eq!(a.theme, b.theme, "the theme changed");
    assert!(a.fonts == b.fonts, "the fonts changed");
}

/// One frame of the embedding app: the editor in `EDITOR`; no viewport command may come out of it.
fn frame(ctx: &Context, app: &mut App, events: Vec<Event>) {
    let input = RawInput { screen_rect: Some(SCREEN), events, ..Default::default() };
    let mut out = ctx.run_ui(input, |ui| {
        ui.scope_builder(UiBuilder::new().max_rect(EDITOR), |ui| app.ui(ui));
    });
    out.textures_delta.clear();
    for (id, v) in &out.viewport_output {
        assert!(v.commands.is_empty(), "viewport commands from the embedded editor ({id:?}): {:?}", v.commands);
    }
}

fn key(k: Key, modifiers: Modifiers) -> Vec<Event> {
    [true, false].map(|pressed| Event::Key { key: k, physical_key: None, pressed, repeat: false, modifiers }).to_vec()
}

#[test]
fn embedded_leaves_the_contexts_look_and_fonts_alone() {
    let ctx = host_ctx();
    let before = global(&ctx);
    let mut app = App::offline(ctx.clone(), kit(), Settings::default(), Host::Embedded(Box::new(NoAudio)));
    for _ in 0..3 {
        frame(&ctx, &mut app, vec![Event::PointerMoved(EDITOR.center())]);
    }
    // embedded, the settings have nothing to set: Cmd+, opens no window even with the pointer over the editor
    frame(&ctx, &mut app, key(Key::Comma, Modifiers::COMMAND));
    assert!(!app.settings_open);
    for _ in 0..3 {
        frame(&ctx, &mut app, vec![]);
    }
    assert_same(&before, &global(&ctx));
    assert!(crate::theme::embedded(&ctx));
}

#[test]
fn embedded_draws_in_our_look_inside_its_own_ui() {
    let ctx = host_ctx();
    let mut app = App::offline(ctx.clone(), kit(), Settings::default(), Host::Embedded(Box::new(NoAudio)));
    let mut seen = None;
    let mut out = ctx.run_ui(RawInput { screen_rect: Some(SCREEN), ..Default::default() }, |ui| {
        ui.scope_builder(UiBuilder::new().max_rect(EDITOR), |ui| {
            app.ui(ui);
            seen = Some(ui.style().visuals.clone());
        });
    });
    out.textures_delta.clear();
    assert!(seen == Some(crate::theme::visuals()));
}

#[test]
fn embedded_keys_act_only_with_the_pointer_over_the_editor() {
    let ctx = host_ctx();
    let mut app = App::offline(ctx.clone(), kit(), Settings::default(), Host::Embedded(Box::new(NoAudio)));
    let outside = pos2(100.0, 400.0);
    for _ in 0..3 {
        frame(&ctx, &mut app, vec![Event::PointerMoved(outside)]);
    }
    let shown = app.selected;
    frame(&ctx, &mut app, key(Key::Num3, Modifiers::NONE));
    frame(&ctx, &mut app, key(Key::Comma, Modifiers::COMMAND));
    assert_eq!(app.selected, shown, "a track key selected a track with the pointer outside the editor");
    assert!(!app.settings_open, "Cmd+, opened the settings with the pointer outside the editor");
    for _ in 0..2 {
        frame(&ctx, &mut app, vec![Event::PointerMoved(EDITOR.center())]);
    }
    frame(&ctx, &mut app, key(Key::Num3, Modifiers::NONE));
    assert_eq!(app.selected, Sel::Track(2));
}

#[test]
fn the_window_still_sets_our_look_for_the_whole_context() {
    let ctx = Context::default();
    crate::theme::apply(&ctx);
    let mut app = App::offline(ctx.clone(), kit(), Settings::default(), Host::Window);
    for _ in 0..3 {
        ctx.run_ui(RawInput { screen_rect: Some(SCREEN), ..Default::default() }, |ui| app.ui(ui)).textures_delta.clear();
    }
    assert_eq!(ctx.options(|o| o.theme_preference), ThemePreference::Dark);
    assert!(ctx.global_style().visuals == crate::theme::visuals());
    // the style the embedded editor uses is the window's whole style (the number formatter compares by pointer)
    let window = (*ctx.global_style()).clone();
    let embedded = Style { number_formatter: window.number_formatter.clone(), ..crate::theme::style() };
    assert!(window == embedded, "the embedded style differs from the window's");
    assert!(ctx.fonts(|f| f.definitions().clone()) == FontDefinitions::default(), "the window's fonts are egui's own");
    assert!(!crate::theme::embedded(&ctx), "the window marked its context as embedded");
}
