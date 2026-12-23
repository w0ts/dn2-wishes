//! The plugin by itself, without a host: its real window, for a look on a system without one. It asks dn2d without looking
//! at USB first, so it can run against `dn2d --fake-kit FILE`.
//! `cargo run --release --example alone --features alone -- --backend dummy --dpi-scale 2`
fn main() {
    dn2ui::link::set_through_dn2d(true);
    nice_plug::prelude::nice_export_standalone::<dn2plug::Dn2Plug>();
}
