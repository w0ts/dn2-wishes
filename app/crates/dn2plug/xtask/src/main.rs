//! `cargo xtask bundle dn2plug --release [cargo build args]` -> target/bundled/Wishes.vst3 and Wishes.clap.
//! `cargo xtask licences OUT` -> the libraries' licence texts (`licences.rs`; OUT is an absolute path).
//!
//! nice-plug's own `nice_plug_xtask::main` changes to the topmost directory holding a Cargo.toml, which here is the
//! app's workspace (app/), where this plugin is not a member. This entry stays in the plugin's own workspace and
//! calls nice-plug's `build` and `bundle` directly.

mod licences;

use std::path::Path;

fn main() -> nice_plug_xtask::Result<()> {
    let root = Path::new(env!("CARGO_MANIFEST_DIR")).parent().ok_or_else(|| std::io::Error::other("xtask has no parent directory"))?;
    std::env::set_current_dir(root)?;
    let mut args = std::env::args().skip(1);
    let usage = "usage: cargo xtask bundle <package> [cargo build arguments]";
    match args.next().as_deref() {
        Some("bundle") => {}
        Some("licences") => {
            let out = args.next().ok_or_else(|| std::io::Error::other("cargo xtask licences OUT"))?;
            return licences::write(root, Path::new(&out)).map_err(|e| std::io::Error::other(e.to_string()).into());
        }
        _ => return Err(std::io::Error::other(usage).into()),
    }
    let package = args.next().ok_or_else(|| std::io::Error::other(usage))?;
    let rest: Vec<String> = args.collect();
    nice_plug_xtask::build(std::slice::from_ref(&package), &rest)?;
    nice_plug_xtask::bundle(&root.join("target"), &package, &rest, false)
}
